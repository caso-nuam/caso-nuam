"""Administrador técnico: gestiona cuentas sin acceso de negocio ni escalamiento."""

from django.contrib.auth.models import Group
from django.urls import reverse

from core.models import User

from .base import CLAVE, Escenario


class AdministradorTecnico(Escenario):
    def setUp(self):
        self.tec = self.usuario("tecnico_sin_super", None, "Administrador técnico", staff=True)
        self.client.login(username="tecnico_sin_super", password=CLAVE)

    def test_gestiona_usuarios_y_corredores(self):
        self.assertEqual(self.client.get(reverse("admin:core_user_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:core_user_add")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:core_broker_changelist")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:core_user_change", args=[self.operador_a.pk])).status_code, 200)

    def test_cambia_el_rol_y_el_corredor_de_un_usuario(self):
        url = reverse("admin:core_user_change", args=[self.consultor_a.pk])
        datos = {
            "username": "consultor_a",
            "is_active": "on",
            "groups": [Group.objects.get(name="Operador").pk],
            "broker": self.b.pk,
            "date_joined_0": "2026-12-01",
            "date_joined_1": "00:00:00",
        }
        respuesta = self.client.post(url, datos)
        self.assertEqual(
            respuesta.status_code, 302, getattr(respuesta, "context", None) and respuesta.context["errors"]
        )
        self.consultor_a.refresh_from_db()
        self.assertEqual(self.consultor_a.broker, self.b)
        self.assertEqual(list(self.consultor_a.groups.values_list("name", flat=True)), ["Operador"])

    def test_no_puede_hacerse_superusuario(self):
        url = reverse("admin:core_user_change", args=[self.tec.pk])
        self.client.post(
            url,
            {
                "username": "tecnico_sin_super",
                "is_active": "on",
                "is_staff": "on",
                "is_superuser": "on",
                "groups": [Group.objects.get(name="Administrador técnico").pk],
            },
        )
        self.tec.refresh_from_db()
        self.assertFalse(self.tec.is_superuser)

    def test_no_edita_superusuarios_ni_borra_cuentas(self):
        url = reverse("admin:core_user_change", args=[self.tecnico.pk])
        self.assertEqual(self.client.post(url, {"username": "otro", "is_active": ""}).status_code, 403)
        self.tecnico.refresh_from_db()
        self.assertEqual(self.tecnico.username, "admin_tecnico")
        self.assertEqual(
            self.client.post(reverse("admin:core_user_delete", args=[self.operador_a.pk])).status_code, 403
        )

    def test_no_ve_calificaciones_ni_log_en_el_admin(self):
        self.assertEqual(self.client.get(reverse("admin:core_qualification_changelist")).status_code, 403)
        self.assertEqual(self.client.get(reverse("admin:core_auditevent_changelist")).status_code, 403)
        self.assertEqual(self.client.get(reverse("calificaciones")).status_code, 403)

    def test_staff_sin_el_grupo_no_entra_al_admin(self):
        User.objects.create_user("staff_suelto", password=CLAVE, is_staff=True)
        self.client.login(username="staff_suelto", password=CLAVE)
        respuesta = self.client.get(reverse("admin:index"))
        self.assertRedirects(respuesta, f"{reverse('admin:login')}?next={reverse('admin:index')}")
