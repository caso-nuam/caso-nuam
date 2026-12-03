"""D-02: protección del log de auditoría en la base de datos (PostgreSQL).

Un disparador rechaza cualquier DELETE sobre core_auditevent y cualquier
UPDATE que cambie algo distinto de ``delivered_at`` (la marca de entrega a
MongoDB). Así el log queda protegido aunque alguien use SQL directo o una
operación masiva de Django. En SQLite (solo pruebas rápidas y demostración)
la protección queda en la aplicación (AuditEventQuerySet y AuditEvent).
"""

from django.db import migrations

CREAR = """
CREATE OR REPLACE FUNCTION core_auditevent_solo_insercion() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'El log de auditoría es de solo inserción (DELETE rechazado).';
    END IF;
    IF (to_jsonb(NEW) - 'delivered_at') IS DISTINCT FROM (to_jsonb(OLD) - 'delivered_at') THEN
        RAISE EXCEPTION 'El log de auditoría es de solo inserción (solo se puede marcar la entrega).';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS core_auditevent_solo_insercion ON core_auditevent;
CREATE TRIGGER core_auditevent_solo_insercion
    BEFORE UPDATE OR DELETE ON core_auditevent
    FOR EACH ROW EXECUTE FUNCTION core_auditevent_solo_insercion();
"""

QUITAR = """
DROP TRIGGER IF EXISTS core_auditevent_solo_insercion ON core_auditevent;
DROP FUNCTION IF EXISTS core_auditevent_solo_insercion();
"""


def crear(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(CREAR)


def quitar(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        schema_editor.execute(QUITAR)


class Migration(migrations.Migration):
    dependencies = [("core", "0004_monto_ocho_decimales")]

    operations = [migrations.RunPython(crear, quitar)]
