"""Un corredor cierra sesión y otro entra en el mismo equipo: el segundo no
ve, modifica ni elimina lo del primero, y el navegador no guarda en caché
las páginas con datos de la sesión anterior."""

from django.urls import reverse

from core.models import AuditEvent, Qualification

from .base import CLAVE, Escenario


class SesionCompartida(Escenario):
    def setUp(self):
        self.local_a = self.calificacion(self.a, "LOCAL", instrument="SOLO-A")

    def test_paginas_de_la_sesion_no_quedan_en_cache(self):
        self.client.login(username="operador_a", password=CLAVE)
        for url in (reverse("calificaciones"), reverse("detalle", args=[self.local_a.pk]), reverse("carga")):
            control = self.client.get(url)["Cache-Control"]
            for directiva in ("no-store", "no-cache", "private", "must-revalidate"):
                self.assertIn(directiva, control, url)

    def test_cerrar_sesion_pide_borrar_la_cache_del_sitio(self):
        self.client.login(username="operador_a", password=CLAVE)
        respuesta = self.client.post(reverse("logout"))
        self.assertEqual(respuesta["Clear-Site-Data"], '"cache"')
        self.assertIn("no-store", respuesta["Cache-Control"])

    def test_el_corredor_siguiente_no_ve_ni_toca_lo_del_anterior(self):
        self.client.login(username="operador_a", password=CLAVE)
        self.assertContains(self.client.get(reverse("calificaciones")), "SOLO-A")
        self.client.post(reverse("logout"))

        self.client.login(username="operador_b", password=CLAVE)
        self.assertNotContains(self.client.get(reverse("calificaciones")), "SOLO-A")
        filtrada = self.client.get(reverse("calificaciones"), {"instrumento": "SOLO-A"})
        self.assertContains(filtrada, "No se encontraron registros para los filtros seleccionados")
        pk = self.local_a.pk
        for nombre in ("detalle", "modificar", "eliminar"):
            self.assertEqual(self.client.get(reverse(nombre, args=[pk])).status_code, 404, nombre)
        for nombre in ("modificar", "eliminar"):
            self.assertEqual(self.client.post(reverse(nombre, args=[pk]), {"accion": "guardar"}).status_code, 404)
        self.client.post(reverse("logout"))

        self.client.login(username="operador_a", password=CLAVE)
        self.assertContains(self.client.get(reverse("detalle", args=[pk])), "SOLO-A")
        self.assertTrue(Qualification.objects.get(pk=pk).active)
        self.assertFalse(AuditEvent.objects.filter(action__in=["MODIFICACION", "ELIMINACION"]).exists())
