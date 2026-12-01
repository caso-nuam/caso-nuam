"""Auditoría con outbox relacional y entrega idempotente a MongoDB Atlas.

1. ``registrar`` guarda el evento en PostgreSQL dentro de la misma
   transacción que el cambio de negocio.
2. ``sync_audit`` (comando) entrega los pendientes con ``deliver_event``.
   Usa _id = UUID y $setOnInsert, por lo que reintentar no duplica.
   Un fallo de red deja el evento pendiente para el próximo intento.
"""

from django.conf import settings
from django.utils import timezone

from .models import AuditEvent


def registrar(actor, action, record_id, source, changes=None) -> AuditEvent:
    return AuditEvent.objects.create(
        actor=actor,
        broker=actor.broker,
        action=action,
        record_id=str(record_id),
        source=source,
        changes=changes or {},
    )


def deliver_event(event: AuditEvent, collection) -> bool:
    """Entrega un evento. Devuelve True si quedó confirmado en MongoDB."""
    result = collection.update_one({"_id": str(event.event_id)}, {"$setOnInsert": event.as_document()}, upsert=True)
    if not result.acknowledged:
        return False
    event.delivered_at = timezone.now()
    event.save(update_fields=["delivered_at"])
    return True


def sync_pending(collection, limit: int = 500) -> tuple[int, int]:
    """Entrega hasta ``limit`` eventos pendientes. Devuelve (entregados, fallidos)."""
    entregados = fallidos = 0
    for event in AuditEvent.objects.filter(delivered_at__isnull=True).order_by("occurred_at")[:limit]:
        try:
            if deliver_event(event, collection):
                entregados += 1
            else:
                fallidos += 1
        except Exception:  # noqa: BLE001 - el evento queda pendiente para reintento
            fallidos += 1
    return entregados, fallidos


def mongo_collection():
    """Colección de auditoría en Atlas. Requiere MONGODB_URI con TLS."""
    if not settings.MONGODB_URI:
        raise RuntimeError("MONGODB_URI no está configurada: la auditoría queda pendiente en el outbox.")
    from pymongo import MongoClient

    client = MongoClient(settings.MONGODB_URI, w="majority", serverSelectionTimeoutMS=5000)
    return client[settings.MONGODB_DB][settings.MONGODB_AUDIT_COLLECTION]
