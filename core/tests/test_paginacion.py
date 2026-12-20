"""Paginador de la grilla de calificaciones: 15 filas, filtros conservados,
páginas inválidas sin error, accesibilidad y aislamiento por corredor."""

import re

from django.urls import reverse

from core.models import Qualification

from .base import CLAVE, Escenario

LOCALES_A = 17  # más la oficial visible para todos: 18 registros para A
LOCALES_B = 3


class Paginacion(Escenario):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        for i in range(LOCALES_A):
            cls.calificacion(cls.a, Qualification.Origin.LOCAL, sequence=10001 + i, instrument=f"PAG-{i:02d}")
        for i in range(LOCALES_B):
            cls.calificacion(cls.b, Qualification.Origin.LOCAL, sequence=20001 + i, instrument=f"AJENO-{i:02d}")

    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def obtener(self, **parametros):
        respuesta = self.client.get(reverse("calificaciones"), parametros)
        self.assertEqual(respuesta.status_code, 200)
        return respuesta

    def test_pagina_1_muestra_15_filas_con_mas_de_16_registros(self):
        pagina = self.obtener().context["pagina"]
        self.assertEqual(pagina.paginator.count, LOCALES_A + 1)
        self.assertEqual(len(pagina.object_list), 15)
        self.assertEqual(pagina.number, 1)

    def test_pagina_2_muestra_el_resto(self):
        respuesta = self.obtener(page="2")
        pagina = respuesta.context["pagina"]
        self.assertEqual(pagina.number, 2)
        self.assertEqual(len(pagina.object_list), LOCALES_A + 1 - 15)
        self.assertContains(respuesta, "PAG-16</strong>")
        self.assertNotContains(respuesta, "PAG-00</strong>")

    def test_controles_y_totales_visibles(self):
        primera = self.obtener()
        self.assertContains(primera, "Página 1 de 2")
        self.assertContains(primera, f"{LOCALES_A + 1} registros encontrados")
        self.assertContains(primera, ">Siguiente</a>")
        self.assertNotContains(primera, ">Anterior</a>")
        segunda = self.obtener(page="2")
        self.assertContains(segunda, "Página 2 de 2")
        self.assertContains(segunda, ">Anterior</a>")
        self.assertNotContains(segunda, ">Siguiente</a>")

    def test_etiquetas_accesibles(self):
        respuesta = self.obtener(page="2")
        self.assertContains(respuesta, '<nav class="paginacion" aria-label="Paginación de calificaciones">')
        self.assertContains(respuesta, '<span aria-current="page">Página 2 de 2</span>')
        self.assertContains(respuesta, 'aria-label="Anterior: página 1 de 2"')
        primera = self.obtener()
        self.assertContains(primera, 'aria-label="Siguiente: página 2 de 2"')
        # Sin scripts ni estilos inline (CSP): toda etiqueta <script debe traer src.
        for contenido in (respuesta.content.decode(), primera.content.decode()):
            for etiqueta in re.findall(r"<script\b[^>]*>", contenido, flags=re.IGNORECASE):
                self.assertRegex(etiqueta, r"\ssrc\s*=", f"Script inline no permitido: {etiqueta}")
            self.assertNotIn("style=", contenido)

    def test_filtros_se_conservan_en_los_enlaces(self):
        primera = self.obtener(instrumento="PAG", origen="LOCAL")
        self.assertEqual(primera.context["pagina"].paginator.count, LOCALES_A)
        self.assertContains(primera, 'href="?instrumento=PAG&amp;origen=LOCAL&amp;page=2"', html=False)
        segunda = self.obtener(instrumento="PAG", origen="LOCAL", page="2")
        self.assertEqual(len(segunda.context["pagina"].object_list), LOCALES_A - 15)
        self.assertContains(segunda, 'href="?instrumento=PAG&amp;origen=LOCAL&amp;page=1"', html=False)

    def test_enviar_el_formulario_vuelve_a_la_pagina_1(self):
        # El formulario de filtros no lleva el campo page: al buscar se parte de la 1.
        respuesta = self.obtener(page="2")
        self.assertNotContains(respuesta, 'name="page"')
        filtrada = self.obtener(instrumento="PAG")
        self.assertEqual(filtrada.context["pagina"].number, 1)

    def test_cambiar_el_filtro_desde_la_pagina_2_vuelve_a_la_1(self):
        segunda = self.obtener(instrumento="PAG", origen="LOCAL", page="2")
        self.assertEqual(segunda.context["pagina"].number, 2)
        # Parámetros que envía el formulario al cambiar el filtro (sin page).
        nueva = self.obtener(instrumento="PAG-1", origen="LOCAL")
        pagina = nueva.context["pagina"]
        self.assertEqual(pagina.number, 1)
        self.assertEqual(pagina.paginator.count, 7)  # PAG-10 a PAG-16
        self.assertContains(nueva, "Página 1 de 1")
        self.assertContains(nueva, "7 registros encontrados")

    def test_pagina_999_entrega_la_ultima(self):
        pagina = self.obtener(page="999").context["pagina"]
        self.assertEqual(pagina.number, 2)

    def test_pagina_no_numerica_entrega_la_primera(self):
        for valor in ("abc", "1.5", ""):
            with self.subTest(page=valor):
                self.assertEqual(self.obtener(page=valor).context["pagina"].number, 1)

    def test_pagina_cero_o_negativa_entrega_la_primera(self):
        for valor in ("0", "-1"):
            with self.subTest(page=valor):
                self.assertEqual(self.obtener(page=valor).context["pagina"].number, 1)

    def test_aislamiento_total_y_filas_solo_del_corredor(self):
        respuesta_a = self.obtener()
        filas_a = list(respuesta_a.context["pagina"].paginator.object_list)
        self.assertEqual(len(filas_a), LOCALES_A + 1)
        self.assertTrue(all(c.broker_id in (None, self.a.pk) for c in filas_a))
        for page in ("1", "2"):
            self.assertNotContains(self.obtener(page=page), "AJENO-")

        self.client.login(username="operador_b", password=CLAVE)
        respuesta_b = self.obtener()
        pagina_b = respuesta_b.context["pagina"]
        self.assertEqual(pagina_b.paginator.count, LOCALES_B + 1)
        self.assertEqual(pagina_b.paginator.num_pages, 1)
        self.assertContains(respuesta_b, "Página 1 de 1")
        self.assertContains(respuesta_b, f"{LOCALES_B + 1} registros encontrados")
        self.assertNotContains(respuesta_b, "PAG-")
        for page in ("2", "999"):
            with self.subTest(page=page):
                respuesta = self.obtener(page=page)
                self.assertEqual(respuesta.context["pagina"].paginator.count, LOCALES_B + 1)
                self.assertEqual(len(respuesta.context["pagina"].object_list), LOCALES_B + 1)
                self.assertContains(respuesta, "Página 1 de 1")
                self.assertContains(respuesta, f"{LOCALES_B + 1} registros encontrados")
                self.assertNotContains(respuesta, "PAG-")
