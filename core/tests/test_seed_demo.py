"""Datos de demostración: cada corredor tiene operador y auditor (pauta EVA 3, paso 8)."""

from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from core.models import AuditEvent, Qualification, User

CLAVE = "Clave-Demo-2026-segura"


class SeedDemo(TestCase):
    def setUp(self):
        call_command("seed_demo", password=CLAVE, stdout=StringIO())

    def test_crea_las_cuentas_de_ambos_corredores(self):
        cuentas = dict(User.objects.values_list("username", "broker__code"))
        self.assertEqual(cuentas["auditor_b"], "CB")
        self.assertEqual(cuentas["operador_b"], "CB")
        self.assertEqual(cuentas["auditor_a"], "CA")

    def test_el_auditor_b_ve_el_intento_de_b_por_url(self):
        local_a = Qualification.objects.create(
            broker=User.objects.get(username="operador_a").broker,
            origin="LOCAL",
            source="MANUAL",
            fiscal_year=2026,
            market="ACN",
            instrument="SOLO-A",
            payment_date="2026-05-15",
            sequence=10001,
        )
        self.client.post(reverse("login"), {"username": "operador_b", "password": CLAVE})
        self.assertEqual(self.client.get(reverse("detalle", args=[local_a.pk])).status_code, 404)
        self.client.post(reverse("logout"))

        self.client.post(reverse("login"), {"username": "auditor_b", "password": CLAVE})
        historial = self.client.get(reverse("historial"))
        self.assertContains(historial, "Acceso denegado")
        self.assertTrue(AuditEvent.objects.filter(action="DENEGADO", actor__username="operador_b").exists())
