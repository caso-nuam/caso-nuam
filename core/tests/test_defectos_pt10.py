"""Hallazgos de PT-10 en Chrome (09-12-2026): D-07 y D-08."""

from pathlib import Path

from django.conf import settings
from django.urls import reverse

from core.models import Qualification

from .base import CLAVE, Escenario
from .test_ingreso_y_modelo import datos_basicos

CSS = Path(settings.BASE_DIR, "core/static/core/app.css").read_text(encoding="utf-8")


class D07EspaciosAlPegarUnMonto(Escenario):
    """Un espacio antes o después del monto (al pegarlo) no bloquea el cálculo."""

    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def test_el_patron_del_navegador_admite_espacios_alrededor(self):
        self.assertContains(self.client.get(reverse("ingreso")), 'pattern="\\s*[0-9.]*(,[0-9]{1,2})?\\s*"')

    def test_el_servidor_calcula_y_graba_con_espacios_alrededor(self):
        datos = datos_basicos(accion="guardar", monto_25=" 71.298.705 ", monto_30="15.837.333 ")
        respuesta = self.client.post(reverse("ingreso"), datos)
        local = Qualification.objects.get(origin="LOCAL")
        self.assertRedirects(respuesta, reverse("detalle", args=[local.pk]))
        self.assertEqual(str(local.factors.get(position=25).value), "0.19335488")


class D08MensajeDeExitoEnVerde(Escenario):
    def test_el_mensaje_de_exito_usa_el_estilo_verde(self):
        self.client.login(username="operador_a", password=CLAVE)
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="guardar"), follow=True)
        self.assertContains(respuesta, 'class="mensaje success"')
        self.assertIn(".mensaje.exito, .mensaje.success, .mensaje.info {", CSS)
