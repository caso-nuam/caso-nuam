"""D-06: el número de fila informado es la línea real del archivo CSV."""

from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from core.models import CargaArchivo

from .base import CLAVE, Escenario
from .test_carga_csv import LINEAS


class D06NumeroDeFilaConSaltosDeLinea(Escenario):
    def test_el_error_indica_la_linea_real_del_archivo(self):
        self.client.login(username="operador_a", password=CLAVE)
        valida = LINEAS[1].split(";")
        valida[8] = '"Descripción en\ndos líneas"'  # ocupa las líneas 2 y 3 del archivo
        invalida = LINEAS[2].split(";")
        invalida[5] = "9999"  # secuencia inválida, en la línea 4 del archivo
        contenido = "\n".join([LINEAS[0], ";".join(valida), ";".join(invalida)]) + "\n"
        self.client.post(
            reverse("carga"), {"archivo": SimpleUploadedFile("saltos.csv", contenido.encode(), "text/csv")}
        )
        carga = CargaArchivo.objects.get()
        self.assertEqual(carga.filas_ok, 1)
        self.assertEqual([e["fila"] for e in carga.errores], [4])
        self.assertEqual(carga.errores[0]["campo"], "secuencia")
