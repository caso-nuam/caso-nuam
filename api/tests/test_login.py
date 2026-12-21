"""Login, token y cierre de sesión de la API (NUAM-66)."""

from datetime import timedelta

from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from knox.crypto import hash_token
from knox.models import AuthToken

from core.models import AuditEvent

from .base import EscenarioApi


class LoginApi(EscenarioApi):
    def test_login_correcto_entrega_token_y_datos_del_usuario(self):
        respuesta = self.login_api()
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertTrue(datos["token"])
        self.assertEqual(datos["usuario"]["username"], "operador_a")
        self.assertEqual(datos["usuario"]["corredor"], {"codigo": "CA", "nombre": "Corredor A"})
        self.assertEqual(datos["usuario"]["roles"], ["Operador"])

    def test_el_token_vence_a_la_hora_como_la_sesion_web(self):
        antes = timezone.now()
        self.login_api()
        token = AuthToken.objects.get(user=self.operador_a)
        self.assertEqual(settings.SESSION_COOKIE_AGE, 3600)
        self.assertAlmostEqual(token.expiry, antes + timedelta(hours=1), delta=timedelta(seconds=30))

    def test_en_la_base_queda_solo_el_hash_del_token(self):
        token = self.token()
        guardado = AuthToken.objects.get(user=self.operador_a)
        self.assertNotEqual(guardado.digest, token)
        self.assertEqual(guardado.digest, hash_token(token))
        self.assertFalse(AuthToken.objects.filter(digest=token).exists())

    def test_credenciales_invalidas_no_entregan_token(self):
        respuesta = self.login_api(password="clave-equivocada")
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(respuesta.json()["detail"], "Usuario o contraseña incorrectos.")
        self.assertFalse(AuthToken.objects.exists())

    def test_faltan_datos(self):
        cuerpos = ({}, {"username": "operador_a"}, {"username": "", "password": ""}, {"username": 1, "password": 2})
        for cuerpo in cuerpos:
            respuesta = self.client.post(reverse("api:login"), cuerpo, content_type="application/json")
            self.assertEqual(respuesta.status_code, 400, cuerpo)
        self.assertFalse(AuthToken.objects.exists())

    def test_el_login_exitoso_no_se_registra_en_el_log_igual_que_la_web(self):
        antes = AuditEvent.objects.count()
        self.login_api()
        self.assertEqual(AuditEvent.objects.count(), antes)

    def test_el_login_no_abre_sesion_web(self):
        self.login_api()
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertRedirects(self.client.get(reverse("calificaciones")), "/login/?next=/calificaciones/")

    def test_solo_acepta_post(self):
        self.assertEqual(self.client.get(reverse("api:login")).status_code, 405)


class TokenApi(EscenarioApi):
    def test_sin_token_o_con_token_invalido_responde_401(self):
        self.assertEqual(self.client.get(reverse("api:calificaciones")).status_code, 401)
        respuesta = self.get_api("api:calificaciones", "token-que-no-existe")
        self.assertEqual(respuesta.status_code, 401)

    def test_token_vencido_responde_401(self):
        token = self.token()
        AuthToken.objects.update(expiry=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.get_api("api:calificaciones", token).status_code, 401)

    def test_la_cookie_de_la_web_no_sirve_en_la_api(self):
        self.client.login(username="operador_a", password="clave-de-prueba-segura-2026")
        self.assertEqual(self.client.get(reverse("api:calificaciones")).status_code, 401)

    def test_cerrar_sesion_anula_el_token(self):
        token = self.token()
        respuesta = self.client.post(reverse("api:logout"), **self.cabecera(token))
        self.assertEqual(respuesta.status_code, 204)
        self.assertFalse(AuthToken.objects.exists())
        self.assertEqual(self.get_api("api:yo", token).status_code, 401)

    def test_cerrar_sesion_anula_solo_ese_token(self):
        uno, dos = self.token(), self.token()
        self.client.post(reverse("api:logout"), **self.cabecera(uno))
        self.assertEqual(self.get_api("api:yo", dos).status_code, 200)

    def test_yo_devuelve_el_usuario_del_token(self):
        respuesta = self.get_api("api:yo", self.token("operador_b"))
        self.assertEqual(respuesta.json()["corredor"]["codigo"], "CB")

    def test_las_respuestas_no_se_guardan_en_cache(self):
        respuesta = self.get_api("api:calificaciones", self.token())
        self.assertIn("no-store", respuesta["Cache-Control"])
        self.assertEqual(respuesta["Content-Type"], "application/json")
