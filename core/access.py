"""Control de acceso por rol y corredor en cada petición (RF-19, informe 7.1).

Se deniega por defecto: solo acceden a rutas de negocio los usuarios activos
con corredor activo y un grupo de negocio. El administrador técnico queda
fuera de las rutas de negocio aunque sea superusuario.
"""

from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import Exists, OuterRef, Q
from django.http import Http404

from .models import Qualification

OPERADOR = "Operador"
CONSULTOR = "Consultor"
AUDITOR = "Auditor"
ADMIN_TECNICO = "Administrador técnico"
GRUPOS_NEGOCIO = (OPERADOR, CONSULTOR, AUDITOR)
TODOS_LOS_GRUPOS = (*GRUPOS_NEGOCIO, ADMIN_TECNICO)


def roles(user) -> set[str]:
    if not user.is_authenticated:
        return set()
    return set(user.groups.values_list("name", flat=True))


def has_business_access(user, allowed=GRUPOS_NEGOCIO) -> bool:
    """True si el usuario puede operar en las rutas de negocio indicadas."""
    if not (user.is_authenticated and user.is_active):
        return False
    if user.broker is None or not user.broker.active:
        return False
    return bool(roles(user) & set(allowed))


def business_required(*allowed):
    """Decorador de vistas: exige sesión y uno de los roles indicados."""
    permitidos = allowed or GRUPOS_NEGOCIO

    def decorator(view):
        @wraps(view)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not has_business_access(request.user, permitidos):
                raise PermissionDenied("Su perfil no tiene acceso a esta operación.")
            return view(request, *args, **kwargs)

        return wrapper

    return decorator


def visible_qualifications(user):
    """Calificaciones que el usuario puede ver.

    Oficiales de la Bolsa más las locales de su corredor. Cuando existe un
    ajuste local para el mismo evento, se muestra el local y se oculta el
    oficial (prioridad local, RF-13); el oficial no se modifica.
    """
    if not has_business_access(user):
        return Qualification.objects.none()
    locales_del_corredor = Qualification.objects.filter(
        active=True,
        origin=Qualification.Origin.LOCAL,
        broker=user.broker,
        fiscal_year=OuterRef("fiscal_year"),
        market=OuterRef("market"),
        instrument=OuterRef("instrument"),
        payment_date=OuterRef("payment_date"),
        sequence=OuterRef("sequence"),
        dividend_number=OuterRef("dividend_number"),
    )
    return (
        Qualification.objects.filter(active=True)
        .filter(Q(origin=Qualification.Origin.LOCAL, broker=user.broker) | Q(origin=Qualification.Origin.OFICIAL))
        .annotate(tiene_ajuste_local=Exists(locales_del_corredor))
        .exclude(origin=Qualification.Origin.OFICIAL, tiene_ajuste_local=True)
    )


def own_local_or_404(user, pk):
    """Calificación local vigente del corredor de la sesión.

    El dueño se verifica en el servidor: un ID de otro corredor, una oficial
    o un registro eliminado responden 404 aunque se cambie el ID en la URL.
    """
    calificacion = None
    if user.broker_id:
        calificacion = Qualification.objects.filter(
            pk=pk, active=True, origin=Qualification.Origin.LOCAL, broker=user.broker
        ).first()
    if calificacion is None:
        raise Http404("Calificación no encontrada")
    return calificacion
