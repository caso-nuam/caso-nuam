"""Crea datos ficticios para desarrollo y demostración (dos corredores).

Uso: python manage.py seed_demo --password "<clave de al menos 12 caracteres>"
La clave se aplica a todas las cuentas de demostración y no se guarda en el código.
"""

from datetime import date

from django.contrib.auth.models import Group
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from core.access import ADMIN_TECNICO, AUDITOR, CONSULTOR, OPERADOR
from core.calculo import calcular_factores
from core.models import COLUMNAS, Broker, Factor, Qualification, User

# Montos del ejemplo del HDU (hoja 3.2 Homologación de columnas).
MONTOS_HDU = {8: 192770580, 9: 64161878, 10: 0, 11: 111812860, 25: 71298705, 30: 15837333}


class Command(BaseCommand):
    help = "Crea corredores, usuarios por perfil y calificaciones ficticias."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Clave común de las cuentas de demostración")

    @transaction.atomic
    def handle(self, *args, password, **options):
        try:
            validate_password(password)
        except ValidationError as exc:
            raise CommandError("; ".join(exc.messages)) from exc

        a, _ = Broker.objects.get_or_create(code="CA", defaults={"name": "Corredor A (ficticio)"})
        b, _ = Broker.objects.get_or_create(code="CB", defaults={"name": "Corredor B (ficticio)"})

        cuentas = [
            ("operador_a", a, OPERADOR, False),
            ("consultor_a", a, CONSULTOR, False),
            ("auditor_a", a, AUDITOR, False),
            ("operador_b", b, OPERADOR, False),
            # Auditor del Corredor B: muestra en la demo (paso 8) el intento de B por URL.
            ("auditor_b", b, AUDITOR, False),
            ("admin_tecnico", None, ADMIN_TECNICO, True),
        ]
        for username, broker, grupo, staff in cuentas:
            user, _ = User.objects.get_or_create(username=username, defaults={"broker": broker})
            user.broker = broker
            user.is_staff = staff
            user.set_password(password)
            user.save()
            user.groups.set([Group.objects.get(name=grupo)])

        factores = calcular_factores(MONTOS_HDU)
        oficial, creada = Qualification.objects.get_or_create(
            origin=Qualification.Origin.OFICIAL,
            fiscal_year=2026,
            market=Qualification.Market.ACCIONES,
            instrument="INSTR-A",
            payment_date=date(2026, 5, 15),
            sequence=1,
            dividend_number=1,
            defaults={"source": Qualification.Source.SISTEMA, "description": "Dividendo ficticio"},
        )
        if creada:
            Factor.objects.bulk_create(
                [
                    Factor(qualification=oficial, position=c, value=factores[c], amount=MONTOS_HDU.get(c))
                    for c in COLUMNAS
                ]
            )
        self.stdout.write(
            self.style.SUCCESS(
                f"Datos ficticios listos: corredores CA y CB, {len(cuentas)} cuentas y 1 calificación oficial."
            )
        )
