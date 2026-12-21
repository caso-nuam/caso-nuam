"""NUAM-69: correo de recuperación en HTML, con texto alternativo y sin cambiar la lógica del código."""

import re
from datetime import timedelta
from smtplib import SMTPException
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.core import mail
from django.core.mail import EmailMultiAlternatives
from django.test import TestCase
from django.urls import reverse

from core.models import PasswordRecoveryCode
from core.views_recuperacion import ASUNTO_CORREO, SESSION_CODIGO_ID

CORREO = "ana@example.com"
MENSAJE_NEUTRO = "Si existe una cuenta asociada a ese correo"


class CorreoRecuperacionTests(TestCase):
    def setUp(self):
        self.usuario = get_user_model().objects.create_user(
            "ana", email=CORREO, password="Clave-segura-2026!", first_name="Ana María", last_name="Núñez"
        )

    def solicitar(self):
        return self.client.post(reverse("recuperar_contrasena"), {"email": CORREO})

    def html(self, correo):
        alternativas = [contenido for contenido, tipo in correo.alternatives if tipo == "text/html"]
        self.assertEqual(len(alternativas), 1)
        return alternativas[0]

    def test_envia_html_y_texto_con_el_codigo_real(self):
        respuesta = self.solicitar()
        self.assertContains(respuesta, MENSAJE_NEUTRO)
        self.assertEqual(len(mail.outbox), 1)
        correo = mail.outbox[0]
        self.assertEqual(correo.subject, ASUNTO_CORREO)
        self.assertEqual(correo.subject, "Código de recuperación de contraseña - NUAM")
        self.assertEqual(correo.to, [CORREO])

        codigo = re.fullmatch(
            r"Tu código de recuperación es (\d{8})\. Válido por 2 minutos y de un solo uso\.", correo.body
        ).group(1)
        html = self.html(correo)
        self.assertIn(f">{codigo}</div>", html)
        self.assertIn("Recuperación de contraseña", html)
        self.assertIn("Hola Ana María Núñez, tu código de verificación es:", html)
        self.assertIn("<b>2 minutos</b> y es de un solo uso", html)
        self.assertIn("color:#14263d", html)
        self.assertIn("color:#1f63b5", html)
        self.assertNotIn("bloquead", html.lower())
        self.assertNotIn("bloquead", correo.body.lower())

        # El código del correo es el guardado: 8 dígitos, 2 minutos de vigencia.
        registro = PasswordRecoveryCode.objects.get(user=self.usuario)
        self.assertTrue(check_password(codigo, registro.code_hash))
        self.assertAlmostEqual(
            registro.expires_at - registro.created_at, timedelta(minutes=2), delta=timedelta(seconds=1)
        )

    def test_utf8_con_tildes_y_enie(self):
        self.solicitar()
        mensaje = mail.outbox[0].message()
        partes = [p for p in mensaje.walk() if p.get_content_maintype() == "text"]
        self.assertEqual({p.get_content_type() for p in partes}, {"text/plain", "text/html"})
        for parte in partes:
            self.assertEqual(parte.get_content_charset(), "utf-8")
            contenido = parte.get_payload(decode=True).decode("utf-8")
            self.assertIn("código", contenido)
        html = [p for p in partes if p.get_content_type() == "text/html"][0]
        self.assertIn("Núñez", html.get_payload(decode=True).decode("utf-8"))

    def test_nombre_escapado(self):
        self.usuario.first_name = '<script>alert("x")</script>'
        self.usuario.last_name = ""
        self.usuario.save()
        self.solicitar()
        html = self.html(mail.outbox[0])
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_sin_nombre_saludo_neutro(self):
        self.usuario.first_name = self.usuario.last_name = ""
        self.usuario.save()
        self.solicitar()
        self.assertIn("Hola, tu código de verificación es:", self.html(mail.outbox[0]))

    def test_si_el_envio_falla_invalida_el_codigo_y_muestra_el_mensaje_neutro(self):
        with mock.patch.object(EmailMultiAlternatives, "send", side_effect=SMTPException("caído")):
            respuesta = self.solicitar()
        self.assertContains(respuesta, MENSAJE_NEUTRO)
        registro = PasswordRecoveryCode.objects.get(user=self.usuario)
        self.assertIsNotNone(registro.used_at)
        self.assertNotIn(SESSION_CODIGO_ID, self.client.session)

    def test_el_codigo_del_correo_sirve_una_sola_vez(self):
        self.solicitar()
        codigo = re.search(r"\d{8}", mail.outbox[0].body).group()
        self.assertRedirects(
            self.client.post(reverse("verificar_codigo_recuperacion"), {"codigo": codigo}),
            reverse("nueva_contrasena"),
            fetch_redirect_response=False,
        )
        self.assertIsNotNone(PasswordRecoveryCode.objects.get(user=self.usuario).used_at)
