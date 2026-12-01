"""Operaciones de negocio sobre calificaciones locales, con su log.

El ingreso manual, la modificación, la eliminación y la carga masiva usan
estas funciones: una sola regla de grabado y un solo registro de auditoría
para todo el sistema (clases 11 y 12). Cada cambio y su evento de log se
guardan en la misma transacción.
"""

from decimal import Decimal

from django.db import transaction

from . import audit
from .calculo import a_decimal, validar_factores
from .models import COLUMNAS, AuditEvent, Factor, Qualification

CAMPOS_CLAVE = ("fiscal_year", "market", "instrument", "payment_date", "sequence", "dividend_number")
CAMPOS_EDITABLES = ("description", "historical_value", "isfut", "update_factor")


def instantanea(calificacion: Qualification) -> dict:
    """Estado de una calificación para el log (valor anterior o nuevo).

    Solo datos de negocio: nunca contraseñas, tokens ni datos de sesión.
    """
    factores = {f.position: f for f in calificacion.factors.all()}
    return {
        "id": calificacion.pk,
        "corredor": calificacion.broker.code if calificacion.broker else None,
        "origen": calificacion.origin,
        "via": calificacion.source,
        "ejercicio": calificacion.fiscal_year,
        "mercado": calificacion.market,
        "instrumento": calificacion.instrument,
        "fecha_pago": calificacion.payment_date.isoformat(),
        "secuencia": calificacion.sequence,
        "dividendo": calificacion.dividend_number,
        "descripcion": calificacion.description,
        "valor_historico": str(calificacion.historical_value),
        "isfut": calificacion.isfut,
        "factor_actualizacion": str(calificacion.update_factor),
        "vigente": calificacion.active,
        "factores": {str(c): str(factores[c].value) for c in sorted(factores)},
        "montos": {str(c): str(factores[c].amount) for c in sorted(factores) if factores[c].amount is not None},
    }


def _montos_decimales(montos):
    if not montos:
        return {}
    return {c: a_decimal(montos[c], f"Monto col. {c}") for c in COLUMNAS if str(montos.get(c, "")).strip()}


def _escribir_factores(calificacion, factores, montos):
    montos_dec = _montos_decimales(montos)
    calificacion.factors.all().delete()
    Factor.objects.bulk_create(
        [
            Factor(
                qualification=calificacion,
                position=c,
                value=Decimal(str(factores[c])),
                amount=montos_dec.get(c),
            )
            for c in COLUMNAS
        ]
    )


def crear_local(user, datos: dict, factores: dict, montos=None, source=Qualification.Source.MANUAL, extra_log=None):
    """Crea una calificación local del corredor de la sesión y su log.

    El corredor sale de la sesión (``user.broker``), nunca del formulario
    ni del archivo. La llave única de la base impide duplicados.
    """
    validar_factores(factores)
    with transaction.atomic():
        calificacion = Qualification.objects.create(
            broker=user.broker,
            origin=Qualification.Origin.LOCAL,
            source=source,
            **{k: datos[k] for k in (*CAMPOS_CLAVE, *CAMPOS_EDITABLES) if k in datos},
        )
        _escribir_factores(calificacion, factores, montos)
        accion = AuditEvent.Action.CARGA if source == Qualification.Source.ARCHIVO else AuditEvent.Action.INGRESO
        audit.registrar(
            user,
            accion,
            calificacion.pk,
            source,
            {"antes": None, "despues": instantanea(calificacion), **(extra_log or {})},
        )
    return calificacion


def modificar_local(
    user, calificacion, datos: dict, factores: dict, montos=None, source=Qualification.Source.MANUAL, extra_log=None
):
    """Actualiza una calificación local propia y deja antes y después en el log.

    Los campos de la llave no cambian: identifican el evento. La hora de
    modificación (``updated_at``) se actualiza al grabar.
    """
    validar_factores(factores)
    with transaction.atomic():
        calificacion = Qualification.objects.select_for_update().get(
            pk=calificacion.pk, broker=user.broker, origin=Qualification.Origin.LOCAL, active=True
        )
        antes = instantanea(calificacion)
        for campo in CAMPOS_EDITABLES:
            if campo in datos:
                setattr(calificacion, campo, datos[campo])
        calificacion.source = source
        calificacion.save()
        _escribir_factores(calificacion, factores, montos)
        accion = AuditEvent.Action.CARGA if source == Qualification.Source.ARCHIVO else AuditEvent.Action.MODIFICACION
        audit.registrar(
            user,
            accion,
            calificacion.pk,
            source,
            {"antes": antes, "despues": instantanea(calificacion), **(extra_log or {})},
        )
    return calificacion


def eliminar_local(user, calificacion):
    """Eliminación lógica de una calificación local propia, con su log."""
    with transaction.atomic():
        calificacion = Qualification.objects.select_for_update().get(
            pk=calificacion.pk, broker=user.broker, origin=Qualification.Origin.LOCAL, active=True
        )
        antes = instantanea(calificacion)
        calificacion.active = False
        calificacion.save(update_fields=["active", "updated_at"])
        audit.registrar(
            user,
            AuditEvent.Action.ELIMINACION,
            calificacion.pk,
            Qualification.Source.MANUAL,
            {"antes": antes, "despues": instantanea(calificacion)},
        )
    return calificacion


def campos_cambiados(cambios: dict) -> list[str]:
    """Nombres de los campos que difieren entre antes y después en un evento."""
    antes, despues = cambios.get("antes") or {}, cambios.get("despues") or {}
    if not antes:
        return ["registro nuevo"] if despues else []
    resultado = []
    for clave in despues:
        if clave in ("factores", "montos"):
            columnas = [
                f"{'F' if clave == 'factores' else 'M'}{c}"
                for c in despues[clave]
                if (antes.get(clave) or {}).get(c) != despues[clave][c]
            ]
            resultado.extend(columnas)
        elif antes.get(clave) != despues[clave]:
            resultado.append(clave)
    return resultado
