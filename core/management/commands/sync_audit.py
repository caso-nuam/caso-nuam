from django.core.management.base import BaseCommand, CommandError

from core.audit import mongo_collection, sync_pending


class Command(BaseCommand):
    help = "Entrega a MongoDB Atlas los eventos de auditoría pendientes del outbox."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=500)

    def handle(self, *args, limit, **options):
        try:
            collection = mongo_collection()
        except RuntimeError as exc:
            raise CommandError(str(exc)) from exc
        entregados, fallidos = sync_pending(collection, limit=limit)
        self.stdout.write(f"Entregados: {entregados} · Pendientes por error: {fallidos}")
