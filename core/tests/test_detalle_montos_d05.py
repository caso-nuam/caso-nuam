"""D-05 (retest 10-12-2026): el detalle muestra el monto con sus decimales."""

from decimal import Decimal

from django.urls import reverse

from core.models import Factor, Qualification

from .base import CLAVE, Escenario


class DefectoD05Detalle(Escenario):
    def test_el_detalle_no_redondea_el_monto_a_entero(self):
        local = self.calificacion(self.a, Qualification.Origin.LOCAL)
        Factor.objects.filter(qualification=local, position=8).update(amount=Decimal("100.55"))
        Factor.objects.filter(qualification=local, position=9).update(amount=Decimal("192770580"))
        self.client.login(username="operador_a", password=CLAVE)
        respuesta = self.client.get(reverse("detalle", args=[local.pk]))
        self.assertContains(respuesta, "monto 100,55")
        self.assertNotContains(respuesta, "monto 101<")
        self.assertNotContains(respuesta, "580,00")
