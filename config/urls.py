from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import TemplateView

from core import views, views_recuperacion

urlpatterns = [
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="core/login.html",
            redirect_authenticated_user=True,
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),

    # Recuperación de contraseña
    path(
        "recuperar-contrasena/",
        views_recuperacion.solicitar_recuperacion,
        name="recuperar_contrasena",
    ),
    path(
        "recuperar-contrasena/codigo/",
        views_recuperacion.verificar_codigo,
        name="verificar_codigo_recuperacion",
    ),
    path(
        "recuperar-contrasena/nueva/",
        views_recuperacion.establecer_nueva_contrasena,
        name="nueva_contrasena",
    ),

    # Página de bienvenida
    path(
        "bienvenida/",
        TemplateView.as_view(template_name="core/landing.html"),
        name="landing",
    ),

    path("", views.inicio, name="inicio"),
    path("calificaciones/", views.calificaciones, name="calificaciones"),
    path("calificaciones/<int:pk>/", views.detalle, name="detalle"),
    path("calificaciones/<int:pk>/modificar/", views.modificar, name="modificar"),
    path("calificaciones/<int:pk>/eliminar/", views.eliminar, name="eliminar"),
    path("ingreso/", views.ingreso, name="ingreso"),
    path("carga/", views.carga, name="carga"),
    path("carga/<int:pk>/", views.carga_detalle, name="carga_detalle"),
    path("carga/<int:pk>/errores.csv", views.carga_errores, name="carga_errores"),
    path("historial/", views.historial, name="historial"),
    path("historial/<int:pk>/", views.evento, name="evento"),
    path("admin/", admin.site.urls),
    # API JSON de la app Android (NUAM-66); no cambia ninguna ruta de la web.
    path("api/v1/", include("api.urls")),
]

# D-10: la página «Acceso denegado» devuelve a cada perfil a su lugar.
handler403 = "core.views.acceso_denegado"
