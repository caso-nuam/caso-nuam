"""Permisos del grupo Administrador técnico (informe EVA 2, secciones 4 y 7).

Gestiona cuentas de usuario, su asignación a grupos (roles) y corredores.
No recibe permisos sobre calificaciones ni sobre el log de auditoría, y no
puede borrar usuarios: se desactivan para conservar la trazabilidad.
"""

from django.contrib.auth.management import create_permissions
from django.db import migrations

GRUPO = "Administrador técnico"
PERMISOS = (
    ("core", "user", ("add", "change", "view")),
    ("core", "broker", ("add", "change", "view")),
    ("auth", "group", ("view",)),
)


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
    Group.objects.filter(name=GRUPO).first() and Group.objects.get(name=GRUPO).permissions.clear()


class Migration(migrations.Migration):
    dependencies = [("core", "0002_grupos_de_perfil"), ("contenttypes", "0002_remove_content_type_name")]

    operations = [migrations.RunPython(asignar, quitar)]
