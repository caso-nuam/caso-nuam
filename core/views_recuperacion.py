
import secrets
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import EmailMultiAlternatives
from django.db import transaction
from django.shortcuts import redirect, render
from django.template.loader import render_to_string
from django.utils import timezone

from .forms_recuperacion import (
    NuevaContrasenaForm,
    SolicitarRecuperacionForm,
    VerificarCodigoForm,
)
from .models import PasswordRecoveryCode


User = get_user_model()

CODIGO_DURACION_MINUTOS = 2
MAX_INTENTOS_CODIGO = 5
MAX_SOLICITUDES_IP = 5
MAX_SOLICITUDES_USUARIO = 3
VENTANA_SOLICITUDES_MINUTOS = 15
AUTORIZACION_DURACION_MINUTOS = 5

SESSION_CODIGO_ID = "recuperacion_codigo_id"
SESSION_USUARIO_ID = "recuperacion_usuario_id"
SESSION_AUTORIZACION_EXPIRA = "recuperacion_autorizacion_expira"

ASUNTO_CORREO = "Código de recuperación de contraseña - NUAM"


def _obtener_ip(request):
    return request.META.get("REMOTE_ADDR") or None


def _enviar_codigo(usuario, codigo):
    """Envía el código en HTML, con una versión de texto alternativa (UTF-8).

    Solo da formato al correo: no genera ni guarda el código. Si el envío falla,
    la excepción sube a ``solicitar_recuperacion``, que invalida el código.
    """

    texto = (
        f"Tu código de recuperación es {codigo}. "
        f"Válido por {CODIGO_DURACION_MINUTOS} minutos y de un solo uso."
    )
    html = render_to_string(
        "core/correos/recuperacion_codigo.html",
        {
            # La plantilla escapa el nombre (autoescape de Django).
            "nombre": usuario.get_full_name().strip(),
            "codigo": codigo,
            "minutos": CODIGO_DURACION_MINUTOS,
        },
    )
    correo = EmailMultiAlternatives(
        subject=ASUNTO_CORREO,
        body=texto,
        from_email=None,
        to=[usuario.email],
    )
    correo.attach_alternative(html, "text/html")
    correo.send(fail_silently=False)


def solicitar_recuperacion(request):
    """Solicita y envía un código temporal al correo registrado."""

    if request.method == "GET":
        request.session.pop(SESSION_CODIGO_ID, None)
        request.session.pop(SESSION_USUARIO_ID, None)
        request.session.pop(SESSION_AUTORIZACION_EXPIRA, None)

    if request.method == "POST":
        form = SolicitarRecuperacionForm(request.POST)

        if form.is_valid():
            email = form.cleaned_data["email"].strip().lower()
            ahora = timezone.now()
            inicio_ventana = ahora - timedelta(
                minutes=VENTANA_SOLICITUDES_MINUTOS
            )
            ip = _obtener_ip(request)

            mensaje = (
                "Si existe una cuenta asociada a ese correo, "
                "recibirás un código de recuperación."
            )

            if ip:
                solicitudes_ip = PasswordRecoveryCode.objects.filter(
                    requested_ip=ip,
                    created_at__gte=inicio_ventana,
                ).count()

                if solicitudes_ip >= MAX_SOLICITUDES_IP:
                    return render(
                        request,
                        "core/recuperacion_enviada.html",
                        {"mensaje": mensaje},
                    )

            usuarios = User.objects.filter(
                email__iexact=email,
                is_active=True,
            )

            # No recuperar si el correo pertenece a varias cuentas.
            if usuarios.count() != 1:
                return render(
                    request,
                    "core/recuperacion_enviada.html",
                    {"mensaje": mensaje},
                )

            usuario = usuarios.first()

            solicitudes_usuario = PasswordRecoveryCode.objects.filter(
                user=usuario,
                created_at__gte=inicio_ventana,
            ).count()

            if solicitudes_usuario >= MAX_SOLICITUDES_USUARIO:
                return render(
                    request,
                    "core/recuperacion_enviada.html",
                    {"mensaje": mensaje},
                )

            codigo = f"{secrets.randbelow(100_000_000):08d}"

            with transaction.atomic():
                PasswordRecoveryCode.objects.filter(
                    user=usuario,
                    used_at__isnull=True,
                ).update(used_at=ahora)

                registro = PasswordRecoveryCode.objects.create(
                    user=usuario,
                    code_hash=make_password(codigo),
                    expires_at=ahora + timedelta(
                        minutes=CODIGO_DURACION_MINUTOS
                    ),
                    requested_ip=ip,
                )

            request.session[SESSION_CODIGO_ID] = registro.pk
            request.session.pop(SESSION_USUARIO_ID, None)
            request.session.pop(SESSION_AUTORIZACION_EXPIRA, None)
            request.session.set_expiry(300)

            try:
                _enviar_codigo(usuario, codigo)
            except Exception:
                PasswordRecoveryCode.objects.filter(
                    pk=registro.pk,
                    used_at__isnull=True,
                ).update(used_at=timezone.now())

                request.session.pop(SESSION_CODIGO_ID, None)

            return render(
                request,
                "core/recuperacion_enviada.html",
                {"mensaje": mensaje},
            )

    else:
        form = SolicitarRecuperacionForm()

    return render(
        request,
        "core/recuperar_contrasena.html",
        {"form": form},
    )


def verificar_codigo(request):
    """Verifica el código y limita los intentos."""

    codigo_id = request.session.get(SESSION_CODIGO_ID)

    if not codigo_id:
        return redirect("recuperar_contrasena")

    if request.method == "POST":
        form = VerificarCodigoForm(request.POST)

        if form.is_valid():
            codigo_ingresado = form.cleaned_data["codigo"]

            with transaction.atomic():
                try:
                    registro = (
                        PasswordRecoveryCode.objects
                        .select_for_update()
                        .get(pk=codigo_id)
                    )
                except PasswordRecoveryCode.DoesNotExist:
                    form.add_error(
                        "codigo",
                        "El código no es válido. Solicita uno nuevo.",
                    )
                else:
                    ahora = timezone.now()

                    if registro.used_at is not None:
                        form.add_error(
                            "codigo",
                            "El código ya fue utilizado. Solicita uno nuevo.",
                        )

                    elif ahora >= registro.expires_at:
                        registro.used_at = ahora
                        registro.save(update_fields=["used_at"])
                        form.add_error(
                            "codigo",
                            "El código ha vencido. Solicita uno nuevo.",
                        )

                    elif registro.attempts >= MAX_INTENTOS_CODIGO:
                        registro.used_at = ahora
                        registro.save(update_fields=["used_at"])
                        form.add_error(
                            "codigo",
                            "Superaste los 5 intentos. Solicita un código nuevo.",
                        )

                    elif not check_password(
                        codigo_ingresado,
                        registro.code_hash,
                    ):
                        registro.attempts += 1

                        if registro.attempts >= MAX_INTENTOS_CODIGO:
                            registro.used_at = ahora

                        registro.save(
                            update_fields=["attempts", "used_at"]
                        )

                        restantes = MAX_INTENTOS_CODIGO - registro.attempts

                        if restantes > 0:
                            form.add_error(
                                "codigo",
                                f"Código incorrecto. Te quedan {restantes} intentos.",
                            )
                        else:
                            form.add_error(
                                "codigo",
                                "Superaste los 5 intentos. Solicita un código nuevo.",
                            )

                    else:
                        # El código queda consumido y no puede reutilizarse.
                        registro.used_at = ahora
                        registro.save(update_fields=["used_at"])

                        request.session.cycle_key()
                        request.session.pop(SESSION_CODIGO_ID, None)
                        request.session[SESSION_USUARIO_ID] = registro.user_id
                        request.session[SESSION_AUTORIZACION_EXPIRA] = int(
                            (
                                ahora
                                + timedelta(
                                    minutes=AUTORIZACION_DURACION_MINUTOS
                                )
                            ).timestamp()
                        )
                        request.session.set_expiry(300)

                        return redirect("nueva_contrasena")

    else:
        form = VerificarCodigoForm()

    return render(
        request,
        "core/verificar_codigo.html",
        {"form": form},
    )


def establecer_nueva_contrasena(request):
    """Guarda la contraseña únicamente con autorización temporal vigente."""

    usuario_id = request.session.get(SESSION_USUARIO_ID)
    autorizacion_expira = request.session.get(
        SESSION_AUTORIZACION_EXPIRA
    )

    ahora_timestamp = int(timezone.now().timestamp())

    if (
        not usuario_id
        or not autorizacion_expira
        or ahora_timestamp >= autorizacion_expira
    ):
        request.session.pop(SESSION_USUARIO_ID, None)
        request.session.pop(SESSION_AUTORIZACION_EXPIRA, None)
        return redirect("recuperar_contrasena")

    try:
        usuario = User.objects.get(
            pk=usuario_id,
            is_active=True,
        )
    except User.DoesNotExist:
        request.session.pop(SESSION_USUARIO_ID, None)
        request.session.pop(SESSION_AUTORIZACION_EXPIRA, None)
        return redirect("recuperar_contrasena")

    if request.method == "POST":
        form = NuevaContrasenaForm(
            request.POST,
            user=usuario,
        )

        if form.is_valid():
            usuario.set_password(
                form.cleaned_data["nueva_contrasena"]
            )
            usuario.save(update_fields=["password"])

            request.session.pop(SESSION_USUARIO_ID, None)
            request.session.pop(SESSION_AUTORIZACION_EXPIRA, None)
            request.session.pop(SESSION_CODIGO_ID, None)

            return render(
                request,
                "core/recuperacion_completada.html",
            )

    else:
        form = NuevaContrasenaForm(user=usuario)

    return render(
        request,
        "core/nueva_contrasena.html",
        {"form": form},
    )
