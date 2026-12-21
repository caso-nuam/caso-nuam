"""Permisos de la API: denegación por defecto, con las mismas reglas que la web."""

from rest_framework.permissions import BasePermission

from core.access import has_business_access, registrar_denegado


class EsNegocio(BasePermission):
    """Usuario activo, con corredor activo y un rol de negocio (RF-19).

    Reutiliza ``has_business_access`` de la web: el administrador técnico
    queda fuera aunque sea superusuario. El rechazo queda en el log de
    auditoría igual que en la web.
    """

    message = "Su perfil no tiene acceso a esta operación."

    def has_permission(self, request, view):
        if has_business_access(request.user):
            return True
        registrar_denegado(request, "Perfil sin permiso para esta operación (API)")
        return False
