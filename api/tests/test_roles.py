"""Roles en la API: denegación por defecto, como en la web (NUAM-66)."""

from django.contrib.auth.models import Group
from knox.models import AuthToken

from core.models import AuditEvent

from .base import EscenarioApi


class RolesApi(EscenarioApi):
    def test_los_tres_roles_de_negocio_entran_a_la_consulta(self):
        for usuario in ("operador_a", "consultor_a", "auditor_a"):
            token = self.token(usuario)
            self.assertEqual(self.get_api("api:calificaciones", token).status_code, 200, usuario)
            self.assertEqual(self.get_api("api:detalle", token, self.local_a.pk).status_code, 200, usuario)

    def test_el_administrador_tecnico_no_recibe_token(self):
        respuesta = self.login_api("admin_tecnico")
        self.assertEqual(respuesta.status_code, 403)
        self.assertNotIn("token", respuesta.json())
        self.assertFalse(AuthToken.objects.exists())
        evento = AuditEvent.objects.get(action=AuditEvent.Action.DENEGADO)
        self.assertEqual(evento.actor, self.tecnico)
        self.assertEqual(evento.changes["motivo"], "Perfil sin acceso a la API")

    def test_un_token_del_administrador_tecnico_no_ve_datos_de_negocio(self):
        token = self.token_forzado(self.tecnico)
        for nombre, args in (("api:calificaciones", ()), ("api:detalle", (self.oficial.pk,)), ("api:yo", ())):
            self.assertEqual(self.get_api(nombre, token, *args).status_code, 403, nombre)
        self.assertEqual(AuditEvent.objects.filter(actor=self.tecnico, action=AuditEvent.Action.DENEGADO).count(), 3)

    def test_corredor_inactivo_no_recibe_token(self):
        self.a.active = False
        self.a.save()
        self.assertEqual(self.login_api().status_code, 403)
        self.assertFalse(AuthToken.objects.exists())

    def test_si_pierde_el_rol_el_token_deja_de_servir(self):
        token = self.token()
        self.operador_a.groups.remove(Group.objects.get(name="Operador"))
        self.assertEqual(self.get_api("api:calificaciones", token).status_code, 403)

    def test_si_el_corredor_se_desactiva_el_token_deja_de_servir(self):
        token = self.token()
        self.a.active = False
        self.a.save()
        self.assertEqual(self.get_api("api:calificaciones", token).status_code, 403)

    def test_usuario_desactivado_no_puede_usar_su_token(self):
        token = self.token()
        self.operador_a.is_active = False
        self.operador_a.save()
        self.assertEqual(self.get_api("api:calificaciones", token).status_code, 401)
