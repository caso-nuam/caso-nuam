"""Ingreso manual auditado (HU-02), restricciones del modelo y PT-08 parcial."""

from decimal import Decimal

from django.db import IntegrityError, transaction
from django.urls import reverse

from core.models import AuditEvent, Factor, Qualification

from .base import CLAVE, MONTOS_HDU, Escenario


def datos_basicos(**extra):
    datos = {
        "market": "ACN",
        "fiscal_year": "2026",
        "instrument": "instr-nuevo",
        "payment_date": "2026-06-20",
        "sequence": "10001",
        "dividend_number": "0",
        "description": "Dividendo ficticio",
        "historical_value": "0",
        "update_factor": "0",
        "modo": "montos",
    }
    datos.update({f"monto_{c}": str(v) for c, v in MONTOS_HDU.items()})
    datos.update(extra)
    return datos


class IngresoManual(Escenario):
    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def test_calcular_no_graba(self):
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="calcular"))
        self.assertContains(respuesta, "0,30322517")
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())

    def test_grabar_guarda_30_factores_y_evento_de_auditoria(self):
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="guardar"))
        local = Qualification.objects.get(origin="LOCAL")
        self.assertRedirects(respuesta, reverse("detalle", args=[local.pk]))
        self.assertEqual(local.broker, self.a)
        self.assertEqual(local.instrument, "INSTR-NUEVO")
        self.assertEqual(local.factors.count(), 30)
        self.assertEqual(local.factors.get(position=11).value, Decimal("0.30322517"))
        evento = AuditEvent.objects.get()
        self.assertEqual((evento.action, evento.source, evento.actor), ("INGRESO", "MANUAL", self.operador_a))
        self.assertIsNone(evento.delivered_at)

    def test_divisor_cero_no_graba_nada(self):
        datos = datos_basicos(accion="guardar")
        for c in range(8, 20):
            datos[f"monto_{c}"] = "0"
        respuesta = self.client.post(reverse("ingreso"), datos)
        self.assertContains(respuesta, "es cero")
        self.assertEqual(AuditEvent.objects.count(), 0)

    def test_secuencia_local_debe_superar_10000(self):
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="guardar", sequence="10000"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())

    def test_alta_duplicada_se_rechaza(self):
        self.client.post(reverse("ingreso"), datos_basicos(accion="guardar"))
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="guardar"))
        self.assertContains(respuesta, "Ya existe una calificación local")
        self.assertEqual(Qualification.objects.filter(origin="LOCAL").count(), 1)
        self.assertEqual(AuditEvent.objects.count(), 1)


class RestriccionesDelModelo(Escenario):
    def test_local_sin_corredor_se_rechaza(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Qualification.objects.create(
                origin="LOCAL",
                source="MANUAL",
                fiscal_year=2026,
                market="ACN",
                instrument="X",
                payment_date="2026-01-01",
                sequence=10002,
            )

    def test_oficial_con_corredor_se_rechaza(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Qualification.objects.create(
                broker=self.a,
                origin="OFICIAL",
                source="SISTEMA",
                fiscal_year=2026,
                market="ACN",
                instrument="X",
                payment_date="2026-01-01",
                sequence=2,
            )

    def test_factor_fuera_de_rango_se_rechaza_en_la_base(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Factor.objects.filter(qualification=self.oficial, position=8).update(value=Decimal("1.5"))

    def test_mismo_evento_local_en_dos_corredores_es_valido(self):
        self.calificacion(self.a, "LOCAL")
        self.calificacion(self.b, "LOCAL")
        self.assertEqual(Qualification.objects.filter(origin="LOCAL").count(), 2)
