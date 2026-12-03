"""Entrega idempotente del outbox a MongoDB (transporte sustituido)."""

from core import audit
from core.models import AuditEvent

from .base import Escenario


class ResultadoFalso:
    def __init__(self, acknowledged=True):
        self.acknowledged = acknowledged


class ColeccionFalsa:
    def __init__(self, falla=False):
        self.documentos = {}
        self.falla = falla

    def update_one(self, filtro, cambio, upsert):
        if self.falla:
            raise ConnectionError("sin red")
        self.documentos.setdefault(filtro["_id"], cambio["$setOnInsert"])
        return ResultadoFalso()


class EntregaDeAuditoria(Escenario):
    def setUp(self):
        self.evento = audit.registrar(self.operador_a, AuditEvent.Action.INGRESO, 1, "MANUAL", {"campo": "valor"})

    def test_entrega_marca_el_evento_y_usa_el_uuid(self):
        coleccion = ColeccionFalsa()
        self.assertEqual(audit.sync_pending(coleccion), (1, 0))
        self.evento.refresh_from_db()
        self.assertIsNotNone(self.evento.delivered_at)
        self.assertIn(str(self.evento.event_id), coleccion.documentos)

    def test_reintento_no_duplica(self):
        coleccion = ColeccionFalsa()
        audit.deliver_event(self.evento, coleccion)
        audit.deliver_event(self.evento, coleccion)
        self.assertEqual(len(coleccion.documentos), 1)

    def test_fallo_de_red_deja_el_evento_pendiente(self):
        self.assertEqual(audit.sync_pending(ColeccionFalsa(falla=True)), (0, 1))
        self.evento.refresh_from_db()
        self.assertIsNone(self.evento.delivered_at)


class D02LogSoloInsercion(Escenario):
    """D-02: el log no se modifica ni con operaciones masivas ni con SQL directo."""

    def setUp(self):
        self.evento = audit.registrar(self.operador_a, AuditEvent.Action.INGRESO, 1, "MANUAL", {"campo": "valor"})

    def test_update_masivo_se_rechaza(self):
        with self.assertRaises(PermissionError):
            AuditEvent.objects.all().update(record_id="alterado")
        with self.assertRaises(PermissionError):
            AuditEvent.objects.filter(pk=self.evento.pk).update(changes={})
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.record_id, "1")

    def test_delete_masivo_se_rechaza(self):
        with self.assertRaises(PermissionError):
            AuditEvent.objects.all().delete()
        self.assertTrue(AuditEvent.objects.filter(pk=self.evento.pk).exists())

    def test_marcar_la_entrega_sigue_permitido(self):
        from django.utils import timezone

        self.assertEqual(AuditEvent.objects.filter(pk=self.evento.pk).update(delivered_at=timezone.now()), 1)

    def test_sql_directo_rechazado_en_postgresql(self):
        from django.db import DatabaseError, connection, transaction

        if connection.vendor != "postgresql":
            self.skipTest("El disparador de la base existe solo en PostgreSQL.")
        for sql in (
            "UPDATE core_auditevent SET record_id = 'alterado' WHERE id = %s",
            "DELETE FROM core_auditevent WHERE id = %s",
        ):
            with self.assertRaises(DatabaseError), transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(sql, [self.evento.pk])
        self.evento.refresh_from_db()
        self.assertEqual(self.evento.record_id, "1")
