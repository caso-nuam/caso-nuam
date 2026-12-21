from django.urls import path

from . import views

app_name = "api"

urlpatterns = [
    path("auth/login/", views.Login.as_view(), name="login"),
    path("auth/logout/", views.Logout.as_view(), name="logout"),
    path("yo/", views.Yo.as_view(), name="yo"),
    path("calificaciones/", views.Calificaciones.as_view(), name="calificaciones"),
    path("calificaciones/<int:pk>/", views.Detalle.as_view(), name="detalle"),
]
