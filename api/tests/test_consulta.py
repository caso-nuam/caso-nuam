"""Consulta paginada y detalle de la API (NUAM-66): los mismos datos que la web."""

import re

from django.urls import reverse

from core.models import COLUMNAS, Factor, Qualification
from core.tests.base import CLAVE

from .base import EscenarioApi

OCHO_DECIMALES = re.compile(r"^-?\d+\.\d{8}$")


class ConsultaApi(EscenarioApi):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        # 20 locales de A + la local A y la oficial = 22 visibles para A.
        for i in range(20):
            cls.calificacion(cls.a, Qualification.Origin.LOCAL, sequence=30000 + i, instrument=f"INSTR-{i:02d}")

    def setUp(self):
        self.tk = self.token()

    def pagina(self, **datos):
        return self.get_api("api:calificaciones", self.tk, datos=datos).json()

    def test_quince_filas_por_pagina(self):
        uno, dos = self.pagina(), self.pagina(page=2)
        self.assertEqual((uno["count"], uno["num_pages"], uno["page_size"]), (22, 2, 15))
        self.assertEqual((len(uno["results"]), len(dos["results"])), (15, 7))
        self.assertFalse({f["id"] for f in uno["results"]} & {f["id"] for f in dos["results"]})

    def test_paginas_invalidas_no_fallan(self):
        for valor, esperada in (("abc", 1), ("999", 2), ("0", 1), ("-3", 1), ("", 1)):
            self.assertEqual(self.pagina(page=valor)["page"], esperada, valor)

    def test_el_orden_es_el_mismo_de_la_web(self):
        web = self.client_class()
        web.login(username="operador_a", password=CLAVE)
        for numero in (1, 2):
            pagina_web = web.get(reverse("calificaciones"), {"page": numero}).context["pagina"]
            self.assertEqual([c.pk for c in pagina_web], [f["id"] for f in self.pagina(page=numero)["results"]])

    def test_filtros(self):
        self.assertEqual(self.pagina(origen="OFICIAL")["count"], 1)
        self.assertEqual(self.pagina(origen="LOCAL")["count"], 21)
        self.assertEqual(self.pagina(instrumento="instr-0")["count"], 10)
        self.assertEqual(self.pagina(mercado="CFI")["count"], 0)
        self.assertEqual(self.pagina(ejercicio="2026")["count"], 22)

    def test_filtros_alterados_no_amplian_la_consulta(self):
        for datos in ({"ejercicio": "abc"}, {"mercado": "XXX"}, {"origen": "TODOS"}):
            respuesta = self.pagina(**datos)
            self.assertEqual(respuesta["count"], 0, datos)
            self.assertFalse(respuesta["filtros_validos"])

    def test_los_30_factores_viajan_como_texto_con_8_decimales(self):
        fila = self.pagina(instrumento="LOCAL-A")["results"][0]
        self.assertEqual(fila["id"], self.local_a.pk)
        self.assertEqual(list(fila["factores"]), [str(c) for c in COLUMNAS])
        for columna, valor in fila["factores"].items():
            self.assertRegex(valor, OCHO_DECIMALES)
            guardado = Factor.objects.get(qualification=self.local_a, position=int(columna)).value
            self.assertEqual(valor, f"{guardado:.8f}")
        self.assertRegex(fila["suma_8_19"], OCHO_DECIMALES)

    def test_detalle_con_los_30_factores(self):
        datos = self.get_api("api:detalle", self.tk, self.local_a.pk).json()
        self.assertEqual([f["columna"] for f in datos["detalle_factores"]], list(COLUMNAS))
        for fila in datos["detalle_factores"]:
            self.assertRegex(fila["factor"], OCHO_DECIMALES)
        self.assertEqual(datos["instrumento"], "LOCAL-A")
        self.assertEqual(datos["origen"], "LOCAL")
