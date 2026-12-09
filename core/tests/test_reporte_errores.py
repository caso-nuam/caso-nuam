"""HU-09 (NUAM-13): descargar el reporte detallado de errores de una carga."""

import csv
import io

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from core import carga_csv
from core.models import AuditEvent, CargaArchivo

from .base import CLAVE, Escenario
from .test_carga_csv import CSV_PRUEBA, csv_con


class HU09ReporteDeErrores(Escenario):
    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def subir(self, contenido: bytes, nombre="carga.csv"):
        return self.client.post(reverse("carga"), {"archivo": SimpleUploadedFile(nombre, contenido, "text/csv")})

    def leer(self, respuesta):
        texto = b"".join(respuesta.streaming_content if respuesta.streaming else [respuesta.content]).decode()
        self.assertTrue(texto.startswith("﻿"), "UTF-8 con BOM para que Excel muestre las tildes")
        return list(csv.reader(io.StringIO(texto.lstrip("﻿")), delimiter=";"))

    def test_descarga_los_mismos_errores_que_muestra_la_pantalla(self):
        self.subir(CSV_PRUEBA, "carga_masiva_prueba_nuam.csv")
        carga = CargaArchivo.objects.get()
        detalle = self.client.get(reverse("carga_detalle", args=[carga.pk]))
        self.assertContains(detalle, reverse("carga_errores", args=[carga.pk]))

        respuesta = self.client.get(reverse("carga_errores", args=[carga.pk]))
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn(f'filename="carga-{carga.pk}-errores.csv"', respuesta["Content-Disposition"])
        filas = self.leer(respuesta)
        self.assertEqual(filas[0], ["Fila", "Campo", "Motivo"])
        self.assertEqual(len(filas) - 1, len(carga.errores))
        esperado = [[str(e["fila"]), e["campo"], e["motivo"]] for e in carga.errores]
        self.assertEqual(filas[1:], esperado)

    def test_carga_sin_errores_no_ofrece_descarga(self):
        self.subir(csv_con(2, 3))
        carga = CargaArchivo.objects.get()
        self.assertNotContains(self.client.get(reverse("carga_detalle", args=[carga.pk])), "Descargar errores")
        self.assertEqual(self.client.get(reverse("carga_errores", args=[carga.pk])).status_code, 404)

    def test_otro_corredor_recibe_404_y_queda_en_el_log(self):
        self.subir(CSV_PRUEBA)
        carga = CargaArchivo.objects.get()
        self.client.logout()
        self.client.login(username="operador_b", password=CLAVE)
        self.assertEqual(self.client.get(reverse("carga_errores", args=[carga.pk])).status_code, 404)
        evento = AuditEvent.objects.get(action=AuditEvent.Action.DENEGADO)
        self.assertEqual(evento.actor.username, "operador_b")
        self.assertEqual(evento.changes["ruta"], reverse("carga_errores", args=[carga.pk]))

    def test_consultor_no_descarga(self):
        self.subir(CSV_PRUEBA)
        carga = CargaArchivo.objects.get()
        self.client.logout()
        self.client.login(username="consultor_a", password=CLAVE)
        self.assertEqual(self.client.get(reverse("carga_errores", args=[carga.pk])).status_code, 403)


class HU09CeldasSeguras(Escenario):
    def test_texto_que_parece_formula_se_neutraliza(self):
        carga = CargaArchivo(errores=[{"fila": 2, "campo": "=HYPERLINK(1)", "motivo": "+cmd"}])
        texto = carga_csv.reporte_errores(carga).decode("utf-8-sig")
        self.assertEqual(texto.splitlines()[1], "2;'=HYPERLINK(1);'+cmd")
