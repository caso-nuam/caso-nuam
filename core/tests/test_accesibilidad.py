"""NUAM-43 (HU-07, criterio 2): etiquetas, foco visible y errores informados con texto.

La auditoría completa con axe-core en el navegador está en pruebas/accesibilidad.py;
estas pruebas cuidan que las correcciones no se pierdan en cambios futuros.
"""

import re
from html.parser import HTMLParser
from pathlib import Path

from django.conf import settings
from django.urls import reverse

from .base import CLAVE, Escenario
from .test_ingreso_y_modelo import datos_basicos

CSS = Path(settings.BASE_DIR, "core/static/core/app.css").read_text(encoding="utf-8")


class Campos(HTMLParser):
    """Reúne los campos visibles y las etiquetas asociadas con for=."""

    def __init__(self):
        super().__init__()
        self.campos, self.etiquetas, self.dentro_de_label = [], set(), 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "label":
            self.dentro_de_label += 1
            if a.get("for"):
                self.etiquetas.add(a["for"])
        elif tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit"):
            self.campos.append((a.get("id"), self.dentro_de_label > 0, a.get("aria-label")))

    def handle_endtag(self, tag):
        if tag == "label":
            self.dentro_de_label -= 1


def contraste(color_a: str, color_b: str) -> float:
    def luminancia(h):
        c = [int(h[i : i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]

    a, b = sorted((luminancia(color_a), luminancia(color_b)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def variable(nombre: str) -> str:
    return re.search(rf"--{nombre}:\s*(#[0-9a-fA-F]{{6}})", CSS).group(1)


class NUAM43Accesibilidad(Escenario):
    def setUp(self):
        self.client.login(username="operador_a", password=CLAVE)

    def assert_campos_con_etiqueta(self, url):
        lector = Campos()
        lector.feed(self.client.get(url).content.decode())
        self.assertTrue(lector.campos, url)
        for id_campo, envuelto, aria in lector.campos:
            self.assertTrue(envuelto or aria or id_campo in lector.etiquetas, f"{url}: campo {id_campo} sin etiqueta")

    def test_todos_los_campos_tienen_etiqueta(self):
        for url in (reverse("calificaciones"), reverse("ingreso"), reverse("carga")):
            self.assert_campos_con_etiqueta(url)

    def test_enlace_para_saltar_al_contenido(self):
        respuesta = self.client.get(reverse("calificaciones"))
        self.assertContains(respuesta, '<a class="saltar" href="#contenido">Saltar al contenido</a>', html=True)
        self.assertContains(respuesta, 'id="contenido"')

    def test_login_tiene_titulo_principal(self):
        self.client.logout()
        self.assertContains(self.client.get(reverse("login")), '<h1 class="titulo">NUAM</h1>', html=True)

    def test_error_de_monto_marca_el_campo_y_lo_enlaza_al_mensaje(self):
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="calcular", monto_9="10,123"))
        html = respuesta.content.decode()
        self.assertIn('id="error-ingreso"', html)
        self.assertRegex(html, r'id="monto_9"[^>]*aria-invalid="true" aria-describedby="error-ingreso"')
        self.assertNotRegex(html, r'id="monto_8"[^>]*aria-invalid')

    def test_error_del_paso_1_queda_enlazado_al_campo(self):
        respuesta = self.client.post(reverse("ingreso"), datos_basicos(accion="calcular", sequence="9999"))
        self.assertRegex(respuesta.content.decode(), r'aria-invalid="true" aria-describedby="id_sequence_error"')

    def test_foco_visible_en_menu_y_pestanas(self):
        self.assertIn(":focus-visible { outline: 3px solid", CSS)
        self.assertIn(".lateral :focus-visible { outline-color: #ffffff; }", CSS)
        self.assertIn(".pestanas input:focus-visible + span", CSS)

    def test_contraste_del_texto_secundario_cumple_aa(self):
        for nombre in ("texto-secundario", "texto-tenue"):
            for fondo in ("#ffffff", variable("superficie-suave"), variable("fondo")):
                self.assertGreaterEqual(contraste(variable(nombre), fondo), 4.5, f"{nombre} sobre {fondo}")
