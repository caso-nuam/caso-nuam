"""Paginador de la grilla de calificaciones: 15 filas, filtros conservados,
páginas inválidas sin error, accesibilidad y aislamiento por corredor."""

import re
from datetime import date

from django.urls import reverse

from core.models import Qualification

from .base import CLAVE, Escenario

LOCALES_A = 17  # más la oficial visible para todos: 18 registros para A
LOCALES_B = 3
NAV = re.compile(r'<nav class="paginacion[^"]*" aria-label="([^"]+)">(.*?)</nav>', re.DOTALL)
HREF = re.compile(r'href="(\?[^"]*page=[^"]*)"')


def navs(respuesta):
    """Lista de (aria-label, hrefs) de cada paginador de la respuesta."""
    return [(etiqueta, HREF.findall(cuerpo)) for etiqueta, cuerpo in NAV.findall(respuesta.content.decode())]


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
        self.assertContains(
            respuesta, '<nav class="paginacion paginacion-arriba" aria-label="Paginación de calificaciones, arriba">'
        )
        self.assertContains(
            respuesta, '<nav class="paginacion paginacion-abajo" aria-label="Paginación de calificaciones, abajo">'
        )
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
        self.assertNotContains(nueva, "Página 1 de")
        self.assertContains(nueva, "7 registros encontrados", count=1)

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
        self.assertNotContains(respuesta_b, "Página 1 de")
        self.assertContains(respuesta_b, f"{LOCALES_B + 1} registros encontrados", count=1)
        self.assertNotContains(respuesta_b, "PAG-")
        for page in ("2", "999"):
            with self.subTest(page=page):
                respuesta = self.obtener(page=page)
                self.assertEqual(respuesta.context["pagina"].paginator.count, LOCALES_B + 1)
                self.assertEqual(len(respuesta.context["pagina"].object_list), LOCALES_B + 1)
                self.assertNotContains(respuesta, "Página 1 de")
                self.assertContains(respuesta, f"{LOCALES_B + 1} registros encontrados", count=1)
                self.assertNotContains(respuesta, "PAG-")

    def test_paginador_arriba_y_abajo_con_los_mismos_enlaces(self):
        for page in ("1", "2"):
            with self.subTest(page=page):
                encontrados = navs(self.obtener(page=page))
                self.assertEqual(
                    [etiqueta for etiqueta, _ in encontrados],
                    ["Paginación de calificaciones, arriba", "Paginación de calificaciones, abajo"],
                )
                (_, arriba), (_, abajo) = encontrados
                self.assertEqual(len(arriba), 1)
                self.assertEqual(arriba, abajo)

    def test_filtros_conservados_en_ambos_paginadores(self):
        respuesta = self.obtener(instrumento="PAG", origen="LOCAL", page="2")
        (_, arriba), (_, abajo) = navs(respuesta)
        self.assertEqual(arriba, ["?instrumento=PAG&amp;origen=LOCAL&amp;page=1"])
        self.assertEqual(abajo, arriba)

    def test_con_15_o_menos_no_hay_enlaces_y_el_total_aparece_una_vez(self):
        # PAG-0 deja PAG-00 a PAG-09: 10 registros, una sola página.
        respuesta = self.obtener(instrumento="PAG-0")
        self.assertEqual(respuesta.context["pagina"].paginator.num_pages, 1)
        self.assertEqual(navs(respuesta), [])
        self.assertIsNone(HREF.search(respuesta.content.decode()))
        self.assertNotContains(respuesta, ">Anterior</a>")
        self.assertNotContains(respuesta, ">Siguiente</a>")
        self.assertContains(respuesta, "10 registros encontrados", count=1)
        self.assertContains(respuesta, '<p class="paginacion paginacion-arriba">10 registros encontrados</p>')

    def test_con_1_registro_el_total_va_en_singular(self):
        # Solo PAG-16 coincide (la oficial INSTR-A no entra en el filtro).
        respuesta = self.obtener(instrumento="PAG-16")
        self.assertEqual(respuesta.context["pagina"].paginator.count, 1)
        self.assertContains(respuesta, '<p class="paginacion paginacion-arriba">1 registro encontrado</p>', count=1)
        self.assertNotContains(respuesta, "registros encontrados")
        self.assertEqual(navs(respuesta), [])

    def test_con_exactamente_15_registros_una_sola_pagina(self):
        # Se dejan 15 locales PAG-xx (PAG-00 a PAG-14) y se filtra por instrumento.
        Qualification.objects.filter(instrument__in=["PAG-15", "PAG-16"]).delete()
        respuesta = self.obtener(instrumento="PAG")
        self.assertEqual(respuesta.context["pagina"].paginator.count, 15)
        self.assertEqual(navs(respuesta), [])
        self.assertContains(respuesta, "15 registros encontrados", count=1)


class OrdenEstable(Escenario):
    """Filas que empatan en ejercicio, instrumento, fecha y secuencia."""

    EMPATADAS = 30

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.empatadas = []
        # Dos que solo difieren en el mercado y el resto en el número de dividendo
        # (ambos campos forman parte de la llave única, no del orden de la grilla).
        for i in range(cls.EMPATADAS):
            cls.empatadas.append(
                Qualification.objects.create(
                    broker=cls.a,
                    origin=Qualification.Origin.LOCAL,
                    source=Qualification.Source.MANUAL,
                    fiscal_year=2026,
                    market=Qualification.Market.CFI if i == 1 else Qualification.Market.ACCIONES,
                    instrument="EMPATE",
                    payment_date=date(2026, 5, 15),
                    sequence=10001,
                    dividend_number=1 if i < 2 else i,
                )
            )

    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def test_la_grilla_ordena_con_id_como_ultimo_criterio(self):
        # Falla en cualquier motor si se quita "id" del orden de la grilla.
        respuesta = self.client.get(reverse("calificaciones"))
        self.assertEqual(
            tuple(respuesta.context["pagina"].paginator.object_list.query.order_by),
            ("-fiscal_year", "instrument", "payment_date", "sequence", "id"),
        )

    def test_cada_fila_aparece_una_sola_vez_al_recorrer_las_paginas(self):
        primera = self.client.get(reverse("calificaciones"))
        paginas = primera.context["pagina"].paginator.num_pages
        self.assertGreater(paginas, 2)
        vistas = []
        for numero in range(1, paginas + 1):
            respuesta = self.client.get(reverse("calificaciones"), {"page": numero})
            vistas.extend(c.pk for c in respuesta.context["pagina"].object_list)
        esperadas = [c.pk for c in self.empatadas] + [self.oficial.pk]
        self.assertCountEqual(vistas, esperadas)
        mercado_distinto = self.empatadas[:2]
        self.assertNotEqual(mercado_distinto[0].market, mercado_distinto[1].market)
        for c in mercado_distinto:
            self.assertEqual(vistas.count(c.pk), 1)
        # El orden dentro del empate sigue el id.
        ids_empate = [pk for pk in vistas if pk != self.oficial.pk]
        self.assertEqual(ids_empate, sorted(ids_empate))
