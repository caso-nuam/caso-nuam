from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .access import ADMIN_TECNICO, roles
from .models import AuditEvent, Broker, Qualification, User


def _puede_administrar(request) -> bool:
    """La administración exige cuenta activa, is_staff y el grupo
    Administrador técnico (informe EVA 2, sección 7.1)."""
    user = request.user
    if not (user.is_active and user.is_staff):
        return False
    return user.is_superuser or ADMIN_TECNICO in roles(user)


admin.site.has_permission = _puede_administrar
admin.site.site_header = "NUAM · Administración técnica"
admin.site.site_title = "NUAM"


@admin.register(User)
class NuamUserAdmin(UserAdmin):
    """Gestión de cuentas, roles (grupos) y corredor.

    Un administrador técnico que no es superusuario no puede otorgar el
    estado de superusuario ni permisos sueltos, ni editar superusuarios:
    así no puede elevar sus propios privilegios. Los cambios quedan en el
    log administrativo de Django.
    """

    fieldsets = (*UserAdmin.fieldsets, ("Corredor", {"fields": ("broker",)}))
    list_display = ("username", "broker", "is_active", "is_staff")
    list_filter = ("broker", "groups", "is_active")

    def get_readonly_fields(self, request, obj=None):
        campos = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            campos += ["is_superuser", "user_permissions", "last_login", "date_joined"]
        return campos

    def has_change_permission(self, request, obj=None):
        if obj is not None and obj.is_superuser and not request.user.is_superuser:
            return False
        return super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        # Las cuentas se desactivan: borrar rompería la trazabilidad del log.
        return request.user.is_superuser and super().has_delete_permission(request, obj)


@admin.register(Broker)
class BrokerAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "active")


@admin.register(Qualification)
class QualificationAdmin(admin.ModelAdmin):
    """Solo lectura: las calificaciones se mantienen por los flujos de negocio."""

    list_display = ("instrument", "origin", "broker", "fiscal_year", "market", "payment_date", "sequence")
    list_filter = ("origin", "market", "fiscal_year", "broker")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AuditEvent)
class AuditEventAdmin(admin.ModelAdmin):
    """El log no se puede crear, editar ni borrar desde la administración."""

    list_display = ("occurred_at", "action", "record_id", "actor", "broker", "delivered_at")
    list_filter = ("action", "broker")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
