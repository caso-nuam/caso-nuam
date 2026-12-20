"""D-10: «Acceso denegado» devuelve a cada perfil a su lugar, sin quedar pegado."""

from django.urls import reverse

from .base import CLAVE, Escenario


class DefectoD10(Escenario):
    def entrar_tecnico(self):
        self.usuario("tecnico_d10", None, "Administrador técnico", staff=True)
        self.client.login(username="tecnico_d10", password=CLAVE)

    def test_auditor_en_ingreso_vuelve_al_tablero(self):
        self.client.login(username="auditor_a", password=CLAVE)
        respuesta = self.client.get(reverse("ingreso"))
        self.assertEqual(respuesta.status_code, 403)
        self.assertContains(respuesta, f'href="{reverse("inicio")}">Volver al inicio', status_code=403)
        self.assertEqual(self.client.get(reverse("inicio")).status_code, 200)

    def test_consultor_en_ingreso_vuelve_al_tablero(self):
        self.client.login(username="consultor_a", password=CLAVE)
        respuesta = self.client.get(reverse("ingreso"))
        self.assertContains(respuesta, "Volver al inicio", status_code=403)
        self.assertNotContains(respuesta, "Cerrar", status_code=403)

    def test_admin_tecnico_en_inicio_va_a_la_administracion(self):
        self.entrar_tecnico()
        self.assertRedirects(self.client.get(reverse("inicio")), reverse("admin:index"))

    def test_admin_tecnico_denegado_vuelve_a_la_administracion(self):
        self.entrar_tecnico()
        respuesta = self.client.get(reverse("calificaciones"))
        self.assertContains(respuesta, f'href="{reverse("admin:index")}"', status_code=403)

    def test_sesion_sin_perfil_valido_vuelve_al_login(self):
        self.a.active = False
        self.a.save()
        self.client.login(username="operador_a", password=CLAVE)
        respuesta = self.client.get(reverse("inicio"))
        self.assertContains(respuesta, f'action="{reverse("logout")}"', status_code=403)
        self.assertContains(respuesta, "csrfmiddlewaretoken", status_code=403)
        self.assertContains(respuesta, "Volver al inicio de sesión", status_code=403)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("login"))
        self.assertRedirects(self.client.get(reverse("inicio")), reverse("landing"))
