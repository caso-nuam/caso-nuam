from .access import ADMIN_TECNICO, AUDITOR, CONSULTOR, OPERADOR, roles


def perfil(request):
    """Roles del usuario para mostrar u ocultar opciones de navegación."""
    r = roles(request.user)
    return {
        "es_operador": OPERADOR in r,
        "es_consultor": CONSULTOR in r,
        "es_auditor": AUDITOR in r,
        "es_admin_tecnico": ADMIN_TECNICO in r,
        "rol_principal": next((g for g in (OPERADOR, AUDITOR, CONSULTOR, ADMIN_TECNICO) if g in r), ""),
    }
