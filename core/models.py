"""Modelo relacional definitivo (informe EVA 2 corregido, sección 6).

PostgreSQL es la base de negocio. MongoDB solo recibe la auditoría mediante el
outbox ``AuditEvent``.
"""

import uuid
from decimal import Decimal

from django.contrib.auth.models import AbstractUser
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

PRIMERA_COLUMNA = 8
ULTIMA_COLUMNA = 37
COLUMNAS = range(PRIMERA_COLUMNA, ULTIMA_COLUMNA + 1)  # 30 factores
COLUMNAS_DISTRIBUCION = range(8, 20)  # divisor y suma ≤ 1
SECUENCIA_MINIMA_LOCAL = 10000


class Broker(models.Model):
    """Corredor de bolsa. Aísla los datos locales y los usuarios."""

    code = models.CharField("código", max_length=20, unique=True)
    name = models.CharField("nombre", max_length=120)
    active = models.BooleanField("activo", default=True)

    class Meta:
        verbose_name = "corredor"
        verbose_name_plural = "corredores"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class User(AbstractUser):
    """Usuario Django con corredor opcional (las cuentas técnicas no tienen)."""

    broker = models.ForeignKey(
        Broker,
        verbose_name="corredor",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"


class Qualification(models.Model):
    """Calificación tributaria de un evento de capital."""

    class Origin(models.TextChoices):
        OFICIAL = "OFICIAL", "Oficial (Bolsa)"
        LOCAL = "LOCAL", "Local (corredor)"

    class Source(models.TextChoices):
        MANUAL = "MANUAL", "Manual"
        ARCHIVO = "ARCHIVO", "Archivo"
        SISTEMA = "SISTEMA", "Sistema"

    class Market(models.TextChoices):
        ACCIONES = "ACN", "Acciones"
        CFI = "CFI", "CFI"
        FONDOS_MUTUOS = "FM", "Fondos mutuos"

    broker = models.ForeignKey(
        Broker,
        verbose_name="corredor",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="qualifications",
    )
    origin = models.CharField("origen", max_length=8, choices=Origin.choices)
    source = models.CharField("vía de ingreso", max_length=8, choices=Source.choices)
    fiscal_year = models.PositiveIntegerField(
        "ejercicio", validators=[MinValueValidator(2000), MaxValueValidator(2100)]
    )
    market = models.CharField("mercado", max_length=3, choices=Market.choices)
    instrument = models.CharField("instrumento", max_length=50)
    payment_date = models.DateField("fecha de pago")
    sequence = models.PositiveBigIntegerField("secuencia del evento")
    dividend_number = models.PositiveBigIntegerField("número de dividendo", default=0)
    description = models.CharField("descripción", max_length=200, blank=True)
    historical_value = models.DecimalField("valor histórico", max_digits=18, decimal_places=2, default=Decimal("0"))
    isfut = models.BooleanField("acogido a ISFUT/ISIFT", default=False)
    update_factor = models.DecimalField(
        "factor de actualización", max_digits=12, decimal_places=8, default=Decimal("0")
    )
    created_at = models.DateTimeField("creado", auto_now_add=True)
    updated_at = models.DateTimeField("última modificación", auto_now=True)
    # Eliminación lógica (clase 12): el registro queda para auditoría y deja
    # de verse; si existía la oficial del mismo evento, vuelve a mostrarse.
    active = models.BooleanField("vigente", default=True)

    class Meta:
        verbose_name = "calificación"
        verbose_name_plural = "calificaciones"
        ordering = ["-fiscal_year", "instrument", "payment_date", "sequence"]
        constraints = [
            # Oficial sin corredor; local con exactamente un corredor.
            models.CheckConstraint(
                name="origen_corredor_coherente",
                condition=(Q(origin="OFICIAL", broker__isnull=True) | Q(origin="LOCAL", broker__isnull=False)),
            ),
            # Clave única local (informe 6): corredor + evento.
            models.UniqueConstraint(
                fields=["broker", "fiscal_year", "market", "instrument", "payment_date", "sequence", "dividend_number"],
                condition=Q(origin="LOCAL", active=True),
                name="clave_unica_local",
            ),
            # Clave equivalente sin corredor para las oficiales.
            models.UniqueConstraint(
                fields=["fiscal_year", "market", "instrument", "payment_date", "sequence", "dividend_number"],
                condition=Q(origin="OFICIAL", active=True),
                name="clave_unica_oficial",
            ),
        ]
        indexes = [models.Index(fields=["broker", "fiscal_year"], name="idx_corredor_ejercicio")]

    def __str__(self) -> str:
        return f"{self.instrument} · {self.get_origin_display()} · {self.sequence}"

    @property
    def is_local(self) -> bool:
        return self.origin == self.Origin.LOCAL

    def event_key(self) -> tuple:
        """Identidad del evento, sin corredor, para aplicar la prioridad local."""
        return (self.fiscal_year, self.market, self.instrument, self.payment_date, self.sequence, self.dividend_number)


class Factor(models.Model):
    """Monto y factor de una columna (8 a 37) de la calificación."""

    qualification = models.ForeignKey(Qualification, on_delete=models.CASCADE, related_name="factors")
    position = models.PositiveSmallIntegerField(
        "columna", validators=[MinValueValidator(PRIMERA_COLUMNA), MaxValueValidator(ULTIMA_COLUMNA)]
    )
    # D-05: la base guarda el monto con la misma precisión con que se calculó
    # el factor (hasta 8 decimales); la pantalla admite como máximo 2.
    amount = models.DecimalField("monto", max_digits=24, decimal_places=8, null=True, blank=True)
    value = models.DecimalField("factor", max_digits=12, decimal_places=8)

    class Meta:
        verbose_name = "factor"
        verbose_name_plural = "factores"
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["qualification", "position"], name="factor_unico_por_columna"),
            models.CheckConstraint(name="columna_8_a_37", condition=Q(position__gte=8, position__lte=37)),
            models.CheckConstraint(name="factor_entre_0_y_1", condition=Q(value__gte=0, value__lte=1)),
        ]

    def __str__(self) -> str:
        return f"F{self.position} = {self.value}"


class AuditEventQuerySet(models.QuerySet):
    """D-02: las operaciones masivas también respetan el «solo inserción».

    ``update()`` solo puede marcar la entrega a MongoDB (``delivered_at``) y
    ``delete()`` siempre se rechaza. En PostgreSQL, además, un disparador de
    la base bloquea cualquier UPDATE o DELETE que venga de otro camino.
    """

    def update(self, **kwargs):
        if set(kwargs) - {"delivered_at"}:
            raise PermissionError("El log de auditoría es de solo inserción.")
        return super().update(**kwargs)

    def delete(self):
        raise PermissionError("El log de auditoría es de solo inserción.")


class AuditEvent(models.Model):
    """Log de auditoría y outbox relacional.

    Se guarda en la misma transacción que el cambio y luego se entrega a
    MongoDB Atlas con ``sync_audit``. Solo inserción: nadie lo edita ni lo
    borra; lo único que cambia es la marca de entrega ``delivered_at``.
    """

    class Action(models.TextChoices):
        INGRESO = "INGRESO", "Ingreso"
        MODIFICACION = "MODIFICACION", "Modificación"
        ELIMINACION = "ELIMINACION", "Eliminación"
        CARGA = "CARGA", "Carga masiva"
        DENEGADO = "DENEGADO", "Acceso denegado"

    event_id = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    broker = models.ForeignKey(Broker, on_delete=models.PROTECT, null=True, related_name="audit_events")
    actor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="audit_events")
    occurred_at = models.DateTimeField(auto_now_add=True)
    action = models.CharField(max_length=12, choices=Action.choices)
    record_id = models.CharField("registro", max_length=64)
    source = models.CharField("vía", max_length=8, choices=Qualification.Source.choices)
    changes = models.JSONField("cambios", default=dict)
    delivered_at = models.DateTimeField(null=True, blank=True)

    objects = AuditEventQuerySet.as_manager()

    class Meta:
        verbose_name = "evento de auditoría"
        verbose_name_plural = "eventos de auditoría"
        ordering = ["-occurred_at"]

    def __str__(self) -> str:
        return f"{self.action} {self.record_id} ({self.event_id})"

    def save(self, *args, **kwargs):
        if self.pk and set(kwargs.get("update_fields") or ()) != {"delivered_at"}:
            raise PermissionError("El log de auditoría es de solo inserción.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("El log de auditoría es de solo inserción.")

    def as_document(self) -> dict:
        """Documento que se envía a MongoDB (_id = UUID, idempotente)."""
        return {
            "_id": str(self.event_id),
            "broker": self.broker.code if self.broker else None,
            "actor": self.actor.username,
            "occurred_at": self.occurred_at.isoformat(),
            "action": self.action,
            "record_id": self.record_id,
            "source": self.source,
            "changes": self.changes,
        }


class CargaArchivo(models.Model):
    """Carga masiva por CSV: archivo original, huella y resultado (clase 12).

    El contenido se guarda en la base (acceso restringido, no se publica
    como archivo estático) para conservar la evidencia de cada carga.
    """

    class Estado(models.TextChoices):
        PREVISTA = "PREVISTA", "En vista previa"
        RECHAZADA = "RECHAZADA", "Rechazada"
        CONFIRMADA = "CONFIRMADA", "Confirmada"

    broker = models.ForeignKey(Broker, on_delete=models.PROTECT, related_name="cargas")
    actor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="cargas")
    created_at = models.DateTimeField("subida", auto_now_add=True)
    confirmed_at = models.DateTimeField("confirmada", null=True, blank=True)
    nombre = models.CharField("archivo", max_length=255)
    sha256 = models.CharField("huella SHA-256", max_length=64)
    tamano = models.PositiveIntegerField("bytes")
    contenido = models.BinaryField("CSV original")
    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.PREVISTA)
    filas_ok = models.PositiveIntegerField(default=0)
    filas_error = models.PositiveIntegerField(default=0)
    creadas = models.PositiveIntegerField(default=0)
    actualizadas = models.PositiveIntegerField(default=0)
    errores = models.JSONField("errores por fila", default=list)

    class Meta:
        verbose_name = "carga de archivo"
        verbose_name_plural = "cargas de archivo"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.get_estado_display()})"

class PasswordRecoveryCode(models.Model):
    """Código temporal para recuperar la contraseña de un usuario."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="password_recovery_codes",
    )
    code_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    used_at = models.DateTimeField(null=True, blank=True)
    requested_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        verbose_name = "código de recuperación"
        verbose_name_plural = "códigos de recuperación"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "expires_at"]),
        ]

    def __str__(self):
        return f"Código de recuperación para {self.user.username}"
