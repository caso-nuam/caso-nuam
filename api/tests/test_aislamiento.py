"""Aislamiento por corredor en la API (NUAM-66): el corredor sale del token."""

from django.urls import reverse

from core.models import AuditEvent, Qualification

from .base import EscenarioApi


def ids(respuesta):
    return {fila["id"] for fila in respuesta.json()["results"]}


class AislamientoApi(EscenarioApi):
    def test_cada_corredor_ve_lo_suyo_y_la_oficial(self):
        visibles_a = ids(self.get_api("api:calificaciones", self.token("operador_a")))
        visibles_b = ids(self.get_api("api:calificaciones", self.token("operador_b")))
        self.assertEqual(visibles_a, {self.local_a.pk, self.oficial.pk})
        self.assertEqual(visibles_b, {self.local_b.pk, self.oficial.pk})

    def test_el_detalle_de_otro_corredor_responde_404_y_queda_en_el_log(self):
        respuesta = self.get_api("api:detalle", self.token("operador_a"), self.local_b.pk)
        self.assertEqual(respuesta.status_code, 404)
        self.assertNotIn("LOCAL-B", respuesta.content.decode())
        evento = AuditEvent.objects.get(action=AuditEvent.Action.DENEGADO)
        self.assertEqual(evento.actor, self.operador_a)
        self.assertEqual(evento.record_id, str(self.local_b.pk))
        self.assertNotIn("LOCAL-B", str(evento.changes))

    def test_ajena_e_inexistente_responden_igual(self):
        token = self.token()
        ajena = self.get_api("api:detalle", token, self.local_b.pk)
        inexistente = self.get_api("api:detalle", token, 999999)
        self.assertEqual((ajena.status_code, ajena.json()), (inexistente.status_code, inexistente.json()))

    def test_un_corredor_en_la_url_no_cambia_el_corredor(self):
        token = self.token("operador_a")
        for parametro in ({"broker": self.b.pk}, {"corredor": "CB"}, {"broker_id": self.b.pk}):
            visibles = ids(self.get_api("api:calificaciones", token, datos=parametro))
            self.assertEqual(visibles, {self.local_a.pk, self.oficial.pk})

    def test_un_corredor_en_el_cuerpo_no_sirve_porque_la_api_es_de_solo_lectura(self):
        respuesta = self.client.post(
            reverse("api:calificaciones"), {"broker": self.b.pk}, content_type="application/json",
            **self.cabecera(self.token()),
        )
        self.assertEqual(respuesta.status_code, 405)

    def test_el_ajuste_local_oculta_la_oficial_solo_para_su_corredor(self):
        ajuste = self.calificacion(self.a, Qualification.Origin.LOCAL, sequence=self.oficial.sequence)
        visibles_a = ids(self.get_api("api:calificaciones", self.token("operador_a")))
        visibles_b = ids(self.get_api("api:calificaciones", self.token("operador_b")))
        self.assertIn(ajuste.pk, visibles_a)
        self.assertNotIn(self.oficial.pk, visibles_a)
        self.assertIn(self.oficial.pk, visibles_b)

    def test_una_calificacion_eliminada_responde_404(self):
        self.local_a.active = False
        self.local_a.save()
        self.assertEqual(self.get_api("api:detalle", self.token(), self.local_a.pk).status_code, 404)
