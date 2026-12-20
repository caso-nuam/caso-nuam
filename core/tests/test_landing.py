"""Landing pública en /bienvenida/: accesible sin sesión y compatible con la CSP."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class LandingTests(TestCase):
    def test_sin_sesion_lleva_al_login(self):
        respuesta = self.client.get(reverse("landing"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, f'href="{reverse("login")}"', count=3)
        self.assertContains(respuesta, "Iniciar sesión")

    def test_con_sesion_lleva_al_mantenedor(self):
        usuario = get_user_model().objects.create_user("visita", password="clave-larga-123")
        self.client.force_login(usuario)
        respuesta = self.client.get(reverse("landing"))
        self.assertContains(respuesta, f'href="{reverse("inicio")}"', count=3)
        self.assertContains(respuesta, "Ir al mantenedor")

    def test_sin_estilos_ni_scripts_en_linea(self):
        html = self.client.get(reverse("landing")).content.decode()
        self.assertNotIn("style=", html)
        self.assertNotIn("<script", html)

    def test_raiz_sin_sesion_redirige_a_la_bienvenida(self):
        self.assertRedirects(self.client.get(reverse("inicio")), reverse("landing"))

    def test_bienvenida_sin_sesion_responde_200_con_enlace_al_login(self):
        respuesta = self.client.get(reverse("landing"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, f'href="{reverse("login")}"')

    def test_paginas_protegidas_sin_sesion_siguen_llevando_al_login(self):
        for nombre in ("calificaciones", "ingreso", "carga", "historial"):
            with self.subTest(pagina=nombre):
                url = reverse(nombre)
                self.assertRedirects(
                    self.client.get(url), f"{reverse('login')}?next={url}", fetch_redirect_response=False
                )

    def test_aviso_de_proyecto_academico(self):
        self.assertContains(self.client.get(reverse("landing")), "No es un sitio oficial de nuam exchange")
