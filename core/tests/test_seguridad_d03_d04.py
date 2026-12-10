"""NUAM-57 (CSP y cookie CSRF HttpOnly) y NUAM-58 (D-03 y D-04)."""

from django.urls import reverse
from django.utils import timezone

from core.forms import DatosBasicosForm
from core.tests.base import Escenario


class PoliticaDeSeguridad(Escenario):
    def test_las_paginas_envian_content_security_policy(self):
        for url in (reverse("login"),):
            csp = self.client.get(url)["Content-Security-Policy"]
            self.assertIn("default-src 'self'", csp)
            self.assertIn("script-src 'self'", csp)
            self.assertIn("frame-ancestors 'none'", csp)
            self.assertNotIn("unsafe-inline", csp)

    def test_la_pagina_con_sesion_tambien_envia_csp(self):
        self.client.force_login(self.operador_a)
        respuesta = self.client.get(reverse("calificaciones"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("default-src 'self'", respuesta["Content-Security-Policy"])

    def test_la_cookie_csrf_es_httponly(self):
        respuesta = self.client.get(reverse("login"))
        self.assertTrue(respuesta.cookies["csrftoken"]["httponly"])


class DefectosD03yD04(Escenario):
    def test_d03_el_detalle_muestra_segundos(self):
        self.client.force_login(self.operador_a)
        calificacion = self.oficial
        respuesta = self.client.get(reverse("detalle", args=[calificacion.pk]))
        esperado = timezone.localtime(calificacion.updated_at).strftime("%d-%m-%Y %H:%M:%S")
        self.assertContains(respuesta, f"Última modificación: {esperado}")

    def test_d04_la_secuencia_no_usa_el_aviso_del_navegador(self):
        html = str(DatosBasicosForm()["sequence"])
        self.assertNotIn("min=", html)

    def test_d04_el_servidor_rechaza_la_secuencia_en_espanol(self):
        formulario = DatosBasicosForm(data={"sequence": "9999"})
        formulario.is_valid()
        self.assertIn("Debe ser mayor a 10.000.", formulario.errors["sequence"])


class DefectoD09(Escenario):
    def test_d09_el_factor_de_actualizacion_no_usa_notacion_cientifica(self):
        local = self.calificacion(self.a, "LOCAL", sequence=10002, instrument="RETEST-D09")
        self.client.force_login(self.operador_a)
        respuesta = self.client.get(reverse("modificar", args=[local.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotContains(respuesta, 'value="0E-8"')
        self.assertContains(respuesta, 'name="update_factor" value="0.00000000"')
