from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AuditEvent, Broker, Qualification, User


@admin.register(User)
class NuamUserAdmin(UserAdmin):
    fieldsets = (*UserAdmin.fieldsets, ("Corredor", {"fields": ("broker",)}))
    list_display = ("username", "broker", "is_active", "is_staff")
    list_filter = ("broker", "groups", "is_active")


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
