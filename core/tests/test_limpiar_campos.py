"""Botón «Limpiar campos» del ingreso guiado, con doble validación."""

from pathlib import Path

from django.conf import settings
from django.urls import reverse

from core.tests.base import Escenario

MENSAJE = "¿Está seguro de que desea limpiar todos los campos?"


class LimpiarCampos(Escenario):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.operador_a)

    def test_el_ingreso_muestra_limpiar_campos_con_confirmacion(self):
        respuesta = self.client.get(reverse("ingreso"))
        self.assertContains(respuesta, "Limpiar campos", count=2)
        self.assertContains(respuesta, f'data-confirmar="{MENSAJE}', count=2)
        self.assertContains(respuesta, f'href="{reverse("ingreso")}"')

    def test_la_confirmacion_usa_un_script_propio_permitido_por_la_csp(self):
        respuesta = self.client.get(reverse("ingreso"))
        self.assertContains(respuesta, 'src="/static/core/confirmar.js"')
        self.assertNotIn("unsafe-inline", respuesta["Content-Security-Policy"])
        self.assertIn("script-src 'self'", respuesta["Content-Security-Policy"])
        script = Path(settings.BASE_DIR, "core", "static", "core", "confirmar.js").read_text(encoding="utf-8")
        self.assertIn("window.confirm", script)
        self.assertIn("preventDefault", script)

    def test_limpiar_lleva_a_un_formulario_vacio(self):
        respuesta = self.client.get(reverse("ingreso"))
        self.assertContains(respuesta, 'name="instrument"')
        self.assertNotContains(respuesta, 'name="instrument" value="')

    def test_modificar_no_ofrece_limpiar(self):
        local = self.calificacion(self.a, "LOCAL", sequence=10077, instrument="NOLIMPIA")
        respuesta = self.client.get(reverse("modificar", args=[local.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, "Limpiar campos")
