"""El administrador técnico ve los bloqueos por intentos fallidos y los levanta.

Desbloquear una cuenta es borrar su registro de intentos (axes.AccessAttempt).
No recibe permisos sobre calificaciones ni sobre el log de auditoría.
"""

from django.contrib.auth.management import create_permissions
from django.db import migrations

GRUPO = "Administrador técnico"
PERMISOS = (("axes", "accessattempt", ("view", "delete")), ("axes", "accesslog", ("view",)))


def asignar(apps, schema_editor):
    for config in apps.get_app_configs():
        config.models_module = True
        create_permissions(config, verbosity=0)
        config.models_module = None
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    grupo, _ = Group.objects.get_or_create(name=GRUPO)
    for app_label, modelo, acciones in PERMISOS:
        for accion in acciones:
            grupo.permissions.add(
                Permission.objects.get(content_type__app_label=app_label, codename=f"{accion}_{modelo}")
            )


def quitar(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    grupo = Group.objects.filter(name=GRUPO).first()
    if grupo:
        grupo.permissions.remove(*Permission.objects.filter(content_type__app_label="axes"))


class Migration(migrations.Migration):
    dependencies = [("core", "0006_accion_acceso_denegado"), ("axes", "0010_accessattemptexpiration")]

    operations = [migrations.RunPython(asignar, quitar)]
