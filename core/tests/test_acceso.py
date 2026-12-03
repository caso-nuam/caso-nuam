"""PT-06 (IDOR) y PT-07 (roles), aislamiento entre corredores y prioridad local."""

from django.urls import reverse

from core.access import visible_qualifications
from core.models import Qualification

from .base import CLAVE, Escenario


class PT06AislamientoEntreCorredores(Escenario):
    def test_id_de_otro_corredor_responde_404(self):
        local_b = self.calificacion(self.b, Qualification.Origin.LOCAL)
        self.client.login(username="operador_a", password=CLAVE)
        respuesta = self.client.get(reverse("detalle", args=[local_b.pk]))
        self.assertEqual(respuesta.status_code, 404)

    def test_la_lista_no_expone_registros_ajenos(self):
        local_b = self.calificacion(self.b, Qualification.Origin.LOCAL, instrument="INSTR-B")
        self.assertNotIn(local_b, visible_qualifications(self.operador_a))
        self.client.login(username="operador_a", password=CLAVE)
        self.assertNotContains(self.client.get(reverse("calificaciones")), "INSTR-B")

    def test_prioridad_local_oculta_el_oficial_del_mismo_evento(self):
        local_a = self.calificacion(self.a, Qualification.Origin.LOCAL, sequence=1)
        visibles = list(visible_qualifications(self.operador_a))
        self.assertIn(local_a, visibles)
        self.assertNotIn(self.oficial, visibles)
        # El oficial sigue visible para otro corredor y no se modificó.
        self.assertIn(self.oficial, visible_qualifications(self.operador_b))


class PT07Roles(Escenario):
    def test_anonimo_va_al_login(self):
        respuesta = self.client.get(reverse("calificaciones"))
        self.assertRedirects(respuesta, f"{reverse('login')}?next={reverse('calificaciones')}")

    def test_consultor_no_puede_ingresar(self):
        self.client.login(username="consultor_a", password=CLAVE)
        self.assertEqual(self.client.get(reverse("calificaciones")).status_code, 200)
        self.assertEqual(self.client.get(reverse("ingreso")).status_code, 403)

    def test_tecnico_superusuario_sin_acceso_de_negocio(self):
        self.client.login(username="admin_tecnico", password=CLAVE)
        self.assertEqual(self.client.get(reverse("calificaciones")).status_code, 403)

    def test_solo_el_auditor_ve_la_auditoria(self):
        self.client.login(username="operador_a", password=CLAVE)
        self.assertEqual(self.client.get(reverse("historial")).status_code, 403)
        self.client.login(username="auditor_a", password=CLAVE)
        self.assertEqual(self.client.get(reverse("historial")).status_code, 200)

    def test_corredor_inactivo_pierde_el_acceso(self):
        self.a.active = False
        self.a.save()
        self.client.login(username="operador_a", password=CLAVE)
        self.assertEqual(self.client.get(reverse("inicio")).status_code, 403)


class AccesoDenegadoRegistrado(Escenario):
    """Guía EVA 3, paso 8: el intento por URL se rechaza y queda registrado."""

    def test_id_ajeno_por_url_queda_en_el_log(self):
        from core.models import AuditEvent

        local_a = self.calificacion(self.a, Qualification.Origin.LOCAL, sequence=10001)
        self.client.login(username="operador_b", password=CLAVE)
        for ruta in ("detalle", "modificar", "eliminar"):
            self.assertEqual(self.client.get(reverse(ruta, args=[local_a.pk])).status_code, 404)
        eventos = AuditEvent.objects.filter(action=AuditEvent.Action.DENEGADO)
        self.assertEqual(eventos.count(), 3)
        evento = eventos.first()
        self.assertEqual((evento.actor, evento.broker, evento.record_id), (self.operador_b, self.b, str(local_a.pk)))
        self.assertIn("ruta", evento.changes)
        self.assertNotIn("instrument", str(evento.changes))  # no expone datos del registro ajeno

    def test_rol_sin_permiso_queda_en_el_log(self):
        from core.models import AuditEvent

        self.client.login(username="consultor_a", password=CLAVE)
        self.assertEqual(self.client.get(reverse("ingreso")).status_code, 403)
        evento = AuditEvent.objects.get(action=AuditEvent.Action.DENEGADO)
        self.assertEqual(evento.changes["ruta"], reverse("ingreso"))

    def test_el_auditor_ve_el_intento(self):
        local_b = self.calificacion(self.b, Qualification.Origin.LOCAL, sequence=10001)
        self.client.login(username="operador_a", password=CLAVE)
        self.client.get(reverse("detalle", args=[local_b.pk]))
        self.client.login(username="auditor_a", password=CLAVE)
        self.assertContains(self.client.get(reverse("historial")), "Acceso denegado")
