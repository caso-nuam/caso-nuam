"""Ayudas comunes de las pruebas de la API (NUAM-66)."""

from django.urls import reverse
from knox.models import AuthToken

from core.models import Qualification
from core.tests.base import CLAVE, Escenario


class EscenarioApi(Escenario):
    """El escenario de la web (corredores A y B, un usuario por perfil) más
    una calificación local de cada corredor."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.local_a = cls.calificacion(cls.a, Qualification.Origin.LOCAL, sequence=20001, instrument="LOCAL-A")
        cls.local_b = cls.calificacion(cls.b, Qualification.Origin.LOCAL, sequence=20002, instrument="LOCAL-B")

    def login_api(self, username="operador_a", password=CLAVE, **extra):
        return self.client.post(
            reverse("api:login"),
            {"username": username, "password": password},
            content_type="application/json",
            **extra,
        )

    def token(self, username="operador_a"):
        respuesta = self.login_api(username)
        self.assertEqual(respuesta.status_code, 200, respuesta.content)
        return respuesta.json()["token"]

    @staticmethod
    def cabecera(token):
        return {"HTTP_AUTHORIZATION": f"Token {token}"}

    def get_api(self, nombre, token, *args, datos=None):
        return self.client.get(reverse(nombre, args=args), datos or {}, **self.cabecera(token))

    @staticmethod
    def token_forzado(user):
        """Token creado directo en la base, para probar usuarios que el login rechaza."""
        return AuthToken.objects.create(user)[1]
