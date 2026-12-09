"""Encabezados de caché para sesiones compartidas en un mismo equipo."""

from django.utils.cache import patch_cache_control


class SinCacheConSesion:
    """Las páginas de una sesión no se guardan en la caché del navegador.

    Así, si un corredor cierra sesión y otro usa el mismo equipo, el botón
    «Atrás» no puede mostrar desde la caché datos del corredor anterior.
    Al cerrar sesión, además, se pide al navegador borrar su caché del sitio.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        autenticado_al_entrar = request.user.is_authenticated
        respuesta = self.get_response(request)
        if autenticado_al_entrar or request.user.is_authenticated:
            patch_cache_control(respuesta, private=True, no_cache=True, no_store=True, must_revalidate=True)
        coincidencia = getattr(request, "resolver_match", None)
        if coincidencia and coincidencia.url_name == "logout" and request.method == "POST":
            respuesta["Clear-Site-Data"] = '"cache"'
        return respuesta
