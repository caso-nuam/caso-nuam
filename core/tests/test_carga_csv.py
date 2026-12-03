"""Carga masiva por CSV: casos 4 a 6 de la clase 12, PT-04, PT-05 y PT-08."""

from pathlib import Path
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from django.urls import reverse

from core import carga_csv
from core.models import AuditEvent, CargaArchivo, Qualification

from .base import CLAVE, Escenario

PRUEBAS = Path(__file__).resolve().parents[2] / "pruebas"
CSV_PRUEBA = (PRUEBAS / "carga_masiva_prueba_nuam.csv").read_bytes()
LINEAS = CSV_PRUEBA.decode("utf-8-sig").splitlines()


def csv_con(*numeros_de_linea: int) -> bytes:
    """Encabezado más las líneas indicadas del CSV de prueba (1 = encabezado)."""
    return ("\n".join([LINEAS[0], *(LINEAS[n - 1] for n in numeros_de_linea)]) + "\n").encode("utf-8")


class CargaCSV(Escenario):
    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def subir(self, contenido: bytes, nombre="carga.csv"):
        return self.client.post(reverse("carga"), {"archivo": SimpleUploadedFile(nombre, contenido, "text/csv")})

    def subir_y_confirmar(self, contenido: bytes):
        self.subir(contenido)
        carga = CargaArchivo.objects.first()
        self.client.post(reverse("carga_detalle", args=[carga.pk]))
        carga.refresh_from_db()
        return carga

    def test_caso_4_csv_valido_crea_con_via_archivo(self):
        carga = self.subir_y_confirmar(csv_con(2, 3, 4))
        self.assertEqual(carga.estado, CargaArchivo.Estado.CONFIRMADA)
        locales = Qualification.objects.filter(origin="LOCAL", broker=self.a)
        self.assertEqual(locales.count(), 3)
        self.assertEqual(set(locales.values_list("source", flat=True)), {"ARCHIVO"})
        hdu = locales.get(instrument="EMPRESA-HDU")
        self.assertEqual(str(hdu.factors.get(position=11).value), "0.30322517")
        self.assertEqual(str(hdu.historical_value), "48.50")
        self.assertEqual(AuditEvent.objects.filter(action="CARGA").count(), 3)
        self.assertEqual(AuditEvent.objects.filter(action="CARGA").first().changes["carga"], carga.pk)

    def test_carga_de_factores_directos(self):
        self.subir_y_confirmar(csv_con(20, 21))
        retail = Qualification.objects.get(instrument="RETAIL-SUR")
        self.assertEqual(str(retail.factors.get(position=8).value), "0.60000000")
        self.assertIsNone(retail.factors.get(position=8).amount)

    def test_caso_5_csv_de_prueba_se_rechaza_con_fila_y_motivo(self):
        respuesta = self.subir(CSV_PRUEBA, "carga_masiva_prueba_nuam.csv")
        carga = CargaArchivo.objects.get()
        self.assertRedirects(respuesta, reverse("carga_detalle", args=[carga.pk]))
        self.assertEqual(carga.estado, CargaArchivo.Estado.RECHAZADA)
        filas = {e["fila"]: e for e in carga.errores}
        self.assertEqual(filas[22]["campo"], "descripcion")  # fórmula =HYPERLINK
        self.assertIn("10.000", filas[23]["motivo"])  # secuencia 9.999
        self.assertIn("es cero", filas[24]["motivo"])
        self.assertIn("negativo", filas[25]["motivo"])
        self.assertIn("N/A", filas[26]["motivo"])
        self.assertEqual(filas[27]["campo"], "instrumento")
        self.assertEqual(filas[28]["campo"], "fecha_pago")  # 31-02-2025
        self.assertIn("BONOS", filas[29]["motivo"])
        self.assertIn("1,05000000", filas[30]["motivo"])
        self.assertIn("8 decimales", filas[31]["motivo"])
        self.assertIn("fila 6", filas[32]["motivo"])  # llave repetida
        self.assertEqual(filas[33]["campo"], "estructura")
        self.assertEqual(filas[34]["campo"], "fecha_pago")  # mes 13
        pagina = self.client.get(reverse("carga_detalle", args=[carga.pk]))
        self.assertContains(pagina, "El lote se rechaza completo")
        self.client.post(reverse("carga_detalle", args=[carga.pk]))
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())

    def test_caso_6_recarga_actualiza_sin_duplicar(self):
        self.subir_y_confirmar(csv_con(2, 3, 4))
        segunda = self.subir_y_confirmar(csv_con(2, 3, 4))
        self.assertEqual((segunda.creadas, segunda.actualizadas), (0, 3))
        self.assertEqual(Qualification.objects.filter(origin="LOCAL", active=True).count(), 3)

    def test_pt05_fallo_a_mitad_de_lote_revierte_todo(self):
        self.subir(csv_con(2, 3, 4))
        carga = CargaArchivo.objects.get()
        real = carga_csv.crear_local
        llamadas = []

        def falla_en_la_segunda(*args, **kwargs):
            llamadas.append(1)
            if len(llamadas) == 2:
                raise IntegrityError("fallo inducido")
            return real(*args, **kwargs)

        with mock.patch.object(carga_csv, "crear_local", side_effect=falla_en_la_segunda):
            self.client.post(reverse("carga_detalle", args=[carga.pk]))
        self.assertFalse(Qualification.objects.filter(origin="LOCAL").exists())
        self.assertFalse(AuditEvent.objects.exists())
        carga.refresh_from_db()
        self.assertEqual(carga.estado, CargaArchivo.Estado.PREVISTA)

    def test_pt08_la_carga_no_toca_la_oficial(self):
        self.subir_y_confirmar(csv_con(2))
        self.oficial.refresh_from_db()
        self.assertEqual(self.oficial.source, "SISTEMA")
        self.assertIsNone(self.oficial.broker)

    def test_se_guarda_el_csv_original_con_su_huella(self):
        contenido = csv_con(2)
        self.subir(contenido)
        carga = CargaArchivo.objects.get()
        self.assertEqual(bytes(carga.contenido), contenido)
        self.assertEqual(carga.sha256, carga_csv.huella(contenido))
        self.assertEqual(carga.actor, self.operador_a)

    def test_excel_renombrado_se_rechaza(self):
        self.subir(b"PK\x03\x04contenido-binario", "planilla.csv")
        self.assertFalse(CargaArchivo.objects.exists())

    def test_separador_coma_se_rechaza(self):
        respuesta = self.subir(LINEAS[0].replace(";", ",").encode() + b"\n", "coma.csv")
        self.assertContains(respuesta, "punto y coma")

    def test_otro_corredor_no_ve_ni_confirma_la_carga(self):
        self.subir(csv_con(2))
        carga = CargaArchivo.objects.get()
        self.client.login(username="operador_b", password=CLAVE)
        self.assertEqual(self.client.get(reverse("carga_detalle", args=[carga.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("carga_detalle", args=[carga.pk])).status_code, 404)

    def test_consultor_no_carga(self):
        self.client.login(username="consultor_a", password=CLAVE)
        self.assertEqual(self.client.get(reverse("carga")).status_code, 403)


class D01MontoGrandeEnCsv(Escenario):
    def test_la_fila_con_monto_gigante_se_informa_en_la_vista_previa(self):
        self.client.login(username="operador_a", password=CLAVE)
        celdas = LINEAS[1].split(";")
        celdas[9] = "99999999999999999999"  # columna c8
        contenido = (LINEAS[0] + "\n" + ";".join(celdas) + "\n").encode()
        self.client.post(reverse("carga"), {"archivo": SimpleUploadedFile("grande.csv", contenido, "text/csv")})
        carga = CargaArchivo.objects.get()
        self.assertEqual(carga.estado, CargaArchivo.Estado.RECHAZADA)
        self.assertIn("supera el máximo permitido", carga.errores[0]["motivo"])
        self.assertEqual(carga.errores[0]["fila"], 2)


class D05DecimalesEnCsv(Escenario):
    def test_monto_con_3_decimales_en_csv_se_informa_por_fila(self):
        self.client.login(username="operador_a", password=CLAVE)
        celdas = LINEAS[1].split(";")
        celdas[9] = "100,555"  # columna c8
        contenido = (LINEAS[0] + "\n" + ";".join(celdas) + "\n").encode()
        self.client.post(reverse("carga"), {"archivo": SimpleUploadedFile("decimales.csv", contenido, "text/csv")})
        carga = CargaArchivo.objects.get()
        self.assertEqual(carga.estado, CargaArchivo.Estado.RECHAZADA)
        self.assertIn("c8: admite como máximo 2 decimales", carga.errores[0]["motivo"])
