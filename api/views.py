"""Endpoints JSON de la app Android (NUAM-66).

Reglas que comparten con la web, sin duplicarlas:
- El corredor sale siempre del usuario del token (``request.user.broker``);
  ningún parámetro ni cuerpo de la petición lo cambia.
- La consulta usa ``visible_qualifications``, ``FiltroForm`` y el mismo
  paginador de la web (15 filas, orden estable).
- Un ID de otro corredor o inexistente responde 404 y queda en el log.
- El login pasa por ``authenticate`` con la solicitud: django-axes cuenta los
  intentos y bloquea la cuenta igual que en la web.
"""

from django.contrib.auth import authenticate, user_logged_in, user_logged_out
from django.core.paginator import Paginator
from django.db.models import Prefetch
from django.utils.cache import patch_cache_control
from knox.models import AuthToken
from rest_framework import status
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from core.access import has_business_access, registrar_denegado, visible_qualifications
from core.forms import FiltroForm
from core.models import AuditEvent, Factor, Qualification
from core.views import FILAS_POR_PAGINA, _numero_de_pagina

from . import serializers

CREDENCIALES_INVALIDAS = "Usuario o contraseña incorrectos."
SIN_ACCESO = "Su perfil no tiene acceso a la aplicación móvil."


class VistaApi(APIView):
    """Base: ninguna respuesta de la API se guarda en caché."""

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        patch_cache_control(response, private=True, no_cache=True, no_store=True, must_revalidate=True)
        return response


class Login(VistaApi):
    """POST {username, password} → token con vencimiento de 1 hora."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        username = request.data.get("username")
        password = request.data.get("password")
        if not isinstance(username, str) or not isinstance(password, str) or not username or not password:
            return Response({"detail": "Ingrese usuario y contraseña."}, status=status.HTTP_400_BAD_REQUEST)

        solicitud = request._request
        user = authenticate(solicitud, username=username, password=password)
        if user is None:
            # Si la cuenta quedó bloqueada, AxesMiddleware reemplaza esta
            # respuesta por la de bloqueo (429), como en la web.
            return Response({"detail": CREDENCIALES_INVALIDAS}, status=status.HTTP_400_BAD_REQUEST)

        if not has_business_access(user):
            # Administrador técnico o usuario sin corredor activo: sin token.
            AuditEvent.objects.create(
                actor=user,
                broker=user.broker,
                action=AuditEvent.Action.DENEGADO,
                record_id="-",
                source=Qualification.Source.SISTEMA,
                changes={"ruta": request.path[:200], "metodo": request.method, "motivo": "Perfil sin acceso a la API"},
            )
            return Response({"detail": SIN_ACCESO}, status=status.HTTP_403_FORBIDDEN)

        instancia, token = AuthToken.objects.create(user)
        # Igual que el login de la web: reinicia el contador de axes y
        # actualiza el último ingreso. No se registra en el log de auditoría.
        user_logged_in.send(sender=user.__class__, request=solicitud, user=user)
        return Response(
            {"token": token, "expira": instancia.expiry.isoformat(), "usuario": serializers.usuario(user)},
            status=status.HTTP_200_OK,
        )


class Logout(VistaApi):
    """Anula el token con que se hizo la petición."""

    permission_classes = [IsAuthenticated]

    def post(self, request):
        request._auth.delete()
        user_logged_out.send(sender=request.user.__class__, request=request._request, user=request.user)
        return Response(status=status.HTTP_204_NO_CONTENT)


class Yo(VistaApi):
    """Datos del usuario del token; la app lo usa para validar el token guardado."""

    def get(self, request):
        return Response(serializers.usuario(request.user))


def _con_factores(qs):
    return qs.prefetch_related(Prefetch("factors", queryset=Factor.objects.order_by("position")))


class Calificaciones(VistaApi):
    """Consulta paginada: la misma de la web, en JSON."""

    def get(self, request):
        filtro = FiltroForm(request.query_params or None)
        qs = visible_qualifications(request.user)
        if filtro.is_bound:
            if filtro.is_valid():
                datos = filtro.cleaned_data
                if datos["mercado"]:
                    qs = qs.filter(market=datos["mercado"])
                if datos["origen"]:
                    qs = qs.filter(origin=datos["origen"])
                if datos["ejercicio"]:
                    qs = qs.filter(fiscal_year=datos["ejercicio"])
                if datos["instrumento"]:
                    qs = qs.filter(instrument__icontains=datos["instrumento"].strip())
            else:
                # Filtros alterados: no se amplía la consulta (igual que la web).
                qs = qs.none()
        pagina = Paginator(
            _con_factores(qs).order_by("-fiscal_year", "instrument", "payment_date", "sequence", "id"),
            FILAS_POR_PAGINA,
        ).get_page(_numero_de_pagina(request.query_params.get("page")))
        return Response(
            {
                "count": pagina.paginator.count,
                "page": pagina.number,
                "num_pages": pagina.paginator.num_pages,
                "page_size": FILAS_POR_PAGINA,
                "filtros_validos": not filtro.is_bound or filtro.is_valid(),
                "results": [serializers.calificacion_resumen(c) for c in pagina],
            }
        )


class Detalle(VistaApi):
    """Detalle con los 30 factores. Ajena o inexistente → 404 y log."""

    def get(self, request, pk):
        calificacion = _con_factores(visible_qualifications(request.user).filter(pk=pk)).first()
        if calificacion is None:
            registrar_denegado(request, "Calificación de otro corredor o inexistente (API)", pk)
            raise NotFound("Calificación no encontrada.")
        return Response(serializers.calificacion_detalle(calificacion))
