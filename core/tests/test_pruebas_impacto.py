"""Pruebas de impacto del HDU (informe U1 §3.3.5) que no tenían una prueba
propia: PI-02 (ingresar y modificar por factores) y PI-03 (instrumento no
inscrito). Las demás PI están cubiertas por los casos de la matriz."""

from django.urls import reverse

from core.models import AuditEvent, Qualification

from .base import CLAVE, Escenario
from .test_ingreso_y_modelo import datos_basicos

FACTORES_HDU = {8: "0,52277431", 9: "0,17400052", 11: "0,30322517", 25: "0,19335488", 30: "0,04294924"}


def por_factores(accion="guardar", **cambios):
    datos = datos_basicos(accion=accion, modo="factores", **cambios)
    datos.update({f"monto_{c}": "" for c in range(8, 38)})
    datos.update({f"factor_{c}": FACTORES_HDU.get(c, "0") for c in range(8, 38)})
    datos.update(cambios)
    return datos


class PruebasDeImpacto(Escenario):
    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def test_pi02_ingresar_y_modificar_por_factores(self):
        respuesta = self.client.post(reverse("ingreso"), por_factores())
        local = Qualification.objects.get(origin="LOCAL")
        self.assertRedirects(respuesta, reverse("detalle", args=[local.pk]))
        self.assertEqual(str(local.factors.get(position=8).value), "0.52277431")
        self.assertIsNone(local.factors.get(position=8).amount)

        cambio = por_factores(factor_8="0,50000000", factor_9="0,19677483")
        self.client.post(reverse("modificar", args=[local.pk]), cambio)
        self.assertEqual(str(local.factors.get(position=8).value), "0.50000000")
        self.assertEqual(str(local.factors.get(position=9).value), "0.19677483")
        self.assertTrue(AuditEvent.objects.filter(action="MODIFICACION", record_id=str(local.pk)).exists())
        grilla = self.client.get(reverse("calificaciones"), {"instrumento": "INSTR-NUEVO"})
        self.assertContains(grilla, "0,50000000")

    def test_pi03_instrumento_no_inscrito_se_ingresa_y_edita(self):
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="guardar", instrument="no-inscrito-x"))
        local = Qualification.objects.get(origin="LOCAL")
        self.assertRedirects(respuesta, reverse("detalle", args=[local.pk]))
        self.assertEqual(local.instrument, "NO-INSCRITO-X")
        self.assertGreater(local.sequence, 10000)
        self.client.post(reverse("modificar", args=[local.pk]), datos_basicos(accion="guardar", monto_9="128.323.756"))
        self.assertEqual(str(local.factors.get(position=9).value), "0.29642325")
