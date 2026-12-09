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


# Política de seguridad de contenido (hallazgo medio de OWASP ZAP, NUAM-57).
# Las plantillas no usan scripts ni estilos dentro del HTML: todo se sirve como
# archivo propio, salvo la fuente Inter de Google Fonts.
POLITICA_CSP = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self' https://fonts.googleapis.com",
        "font-src 'self' https://fonts.gstatic.com",
        "img-src 'self' data:",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",
    ]
)

# La administración técnica es de Django y usa algunos estilos dentro del HTML.
POLITICA_CSP_ADMIN = POLITICA_CSP.replace(
    "style-src 'self' https://fonts.googleapis.com",
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com",
)


class PoliticaSeguridadContenido:
    """Agrega el encabezado Content-Security-Policy a todas las respuestas."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        respuesta = self.get_response(request)
        if "Content-Security-Policy" not in respuesta:
            admin = request.path.startswith("/admin/")
            respuesta["Content-Security-Policy"] = POLITICA_CSP_ADMIN if admin else POLITICA_CSP
        return respuesta
