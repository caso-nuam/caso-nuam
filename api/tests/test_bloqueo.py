"""El bloqueo de django-axes también aplica al login de la API (NUAM-66)."""

from datetime import timedelta

from axes.models import AccessAttempt
from django.conf import settings
from django.urls import reverse
from knox.models import AuthToken

from core.tests.base import CLAVE

from .base import EscenarioApi

BLOQUEO_WEB = "Acceso bloqueado temporalmente por demasiados intentos fallidos."
XHR = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


class BloqueoApi(EscenarioApi):
    def fallar(self, veces, **extra):
        for _ in range(veces):
            respuesta = self.login_api(password="clave-equivocada", **extra)
        return respuesta

    def test_la_configuracion_de_bloqueo_no_cambia(self):
        self.assertEqual(settings.AXES_FAILURE_LIMIT, 5)
        self.assertEqual(settings.AXES_COOLOFF_TIME, timedelta(minutes=15))

    def test_cuatro_fallos_no_bloquean_y_entrar_reinicia_el_contador(self):
        self.assertEqual(self.fallar(4).status_code, 400)
        self.assertEqual(self.login_api().status_code, 200)
        self.assertFalse(AccessAttempt.objects.filter(username="operador_a", failures_since_start__gt=0).exists())

    def test_el_quinto_fallo_bloquea_aunque_despues_la_clave_sea_correcta(self):
        self.assertEqual(self.fallar(5).status_code, 429)
        respuesta = self.login_api()
        self.assertEqual(respuesta.status_code, 429)
        self.assertFalse(AuthToken.objects.exists())

    def test_con_la_cabecera_de_la_app_el_bloqueo_responde_json(self):
        respuesta = self.fallar(5, **XHR)
        self.assertEqual(respuesta.status_code, 429)
        self.assertEqual(respuesta["Content-Type"], "application/json")
        self.assertEqual(respuesta.json()["failure_limit"], 5)

    def test_el_bloqueo_por_la_api_tambien_bloquea_la_web(self):
        self.fallar(5)
        respuesta = self.client.post(reverse("login"), {"username": "operador_a", "password": CLAVE})
        self.assertContains(respuesta, BLOQUEO_WEB, status_code=429)

    def test_el_bloqueo_por_la_web_tambien_bloquea_la_api(self):
        for _ in range(5):
            self.client.post(reverse("login"), {"username": "operador_a", "password": "clave-equivocada"})
        self.assertEqual(self.login_api().status_code, 429)
        self.assertFalse(AuthToken.objects.exists())

    def test_el_bloqueo_es_por_cuenta_e_ip(self):
        self.fallar(5)
        self.assertEqual(self.login_api(REMOTE_ADDR="10.0.0.2").status_code, 200)
        self.assertEqual(self.login_api("operador_b").status_code, 200)

    def test_la_pantalla_de_bloqueo_de_la_web_sigue_igual(self):
        for _ in range(5):
            respuesta = self.client.post(reverse("login"), {"username": "operador_a", "password": "clave-equivocada"})
        self.assertContains(respuesta, BLOQUEO_WEB, status_code=429)
        self.assertTrue(respuesta["Content-Type"].startswith("text/html"))
