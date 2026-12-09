"""Bloqueo tras intentos fallidos (observación 2.1.5.10): 5 intentos por
usuario e IP bloquean el acceso durante 15 minutos."""

from datetime import timedelta

from axes.models import AccessAttempt
from axes.utils import reset
from django.conf import settings
from django.contrib.auth.models import Group
from django.urls import reverse
from django.utils import timezone

from .base import CLAVE, Escenario

BLOQUEO = "Acceso bloqueado temporalmente por demasiados intentos fallidos."


class BloqueoPorIntentosFallidos(Escenario):
    def intentar(self, clave, usuario="operador_a", ip="127.0.0.1"):
        return self.client.post(reverse("login"), {"username": usuario, "password": clave}, REMOTE_ADDR=ip)

    def fallar(self, veces, **kwargs):
        for _ in range(veces):
            respuesta = self.intentar("clave-equivocada", **kwargs)
        return respuesta

    def test_cuatro_fallos_no_bloquean_y_entrar_reinicia_el_contador(self):
        self.assertContains(self.fallar(4), "Usuario o contraseña incorrectos.")
        self.assertRedirects(self.intentar(CLAVE), reverse("inicio"))
        self.assertFalse(AccessAttempt.objects.filter(username="operador_a", failures_since_start__gt=0).exists())

    def test_el_quinto_fallo_bloquea_aunque_despues_la_clave_sea_correcta(self):
        respuesta = self.fallar(5)
        self.assertEqual(respuesta.status_code, 429)
        self.assertContains(respuesta, BLOQUEO, status_code=429)
        respuesta = self.intentar(CLAVE)
        self.assertContains(respuesta, BLOQUEO, status_code=429)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_el_bloqueo_es_por_cuenta_e_ip(self):
        self.fallar(5)
        # La misma cuenta desde otra IP y otra cuenta desde la misma IP siguen entrando.
        self.assertRedirects(self.intentar(CLAVE, ip="10.0.0.2"), reverse("inicio"))
        self.client.logout()
        self.assertRedirects(self.intentar(CLAVE, usuario="operador_b"), reverse("inicio"))

    def test_el_bloqueo_dura_15_minutos(self):
        self.assertEqual(settings.AXES_FAILURE_LIMIT, 5)
        self.assertEqual(settings.AXES_COOLOFF_TIME, timedelta(minutes=15))
        self.fallar(5)
        # Pasados 15 minutos desde el último intento, el bloqueo vence.
        hace_16 = timezone.now() - timedelta(minutes=16)
        AccessAttempt.objects.update(attempt_time=hace_16)
        for intento in AccessAttempt.objects.all():
            if hasattr(intento, "expiration"):
                intento.expiration.expires_at = hace_16
                intento.expiration.save()
        self.assertRedirects(self.intentar(CLAVE), reverse("inicio"))

    def test_al_desbloquear_vuelve_a_entrar(self):
        self.fallar(5)
        reset(username="operador_a")
        self.assertRedirects(self.intentar(CLAVE), reverse("inicio"))

    def test_el_administrador_tecnico_puede_ver_y_levantar_bloqueos(self):
        permisos = set(Group.objects.get(name="Administrador técnico").permissions.values_list("codename", flat=True))
        self.assertTrue({"view_accessattempt", "delete_accessattempt", "view_accesslog"} <= permisos)
        self.assertFalse({"change_qualification", "change_auditevent"} & permisos)
