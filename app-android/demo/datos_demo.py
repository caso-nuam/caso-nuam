"""Datos ficticios extra para mostrar la app Android (NUAM-66, prototipo).

Se ejecuta DESPUÉS de `seed_demo`, solo en una base local de desarrollo:

    python manage.py shell -c "exec(open('app-android/demo/datos_demo.py', encoding='utf-8').read())"

Crea 21 calificaciones locales del Corredor A (con las del seed suman 22 visibles para
operador_a: dos páginas de 15) y 1 local del Corredor B, para comprobar que la app
responde «no encontrada» al pedir un registro de otro corredor. Es idempotente.
No escribe claves ni toca la base de producción.
"""

from datetime import date

from django.db import transaction

from core.calculo import calcular_factores
from core.models import COLUMNAS, Broker, Factor, Qualification

# Mismos montos del ejemplo del HDU que usa seed_demo (hoja 3.2).
MONTOS_HDU = {8: 192770580, 9: 64161878, 10: 0, 11: 111812860, 25: 71298705, 30: 15837333}


def _crear(broker, instrumento, secuencia, mercado, dia):
    calificacion, creada = Qualification.objects.get_or_create(
        broker=broker,
        origin=Qualification.Origin.LOCAL,
        fiscal_year=2026,
        market=mercado,
        instrument=instrumento,
        payment_date=date(2026, 4, dia),
        # Como en la web, la secuencia de una calificación local es mayor a 10.000.
        sequence=10000 + secuencia,
        dividend_number=secuencia,
        defaults={"source": Qualification.Source.MANUAL, "description": "Dato ficticio para la app (NUAM-66)"},
    )
    if creada:
        factores = calcular_factores(MONTOS_HDU)
        Factor.objects.bulk_create(
            [
                Factor(qualification=calificacion, position=c, value=factores[c], amount=MONTOS_HDU.get(c))
                for c in COLUMNAS
            ]
        )
    return creada


with transaction.atomic():
    corredor_a = Broker.objects.get(code="CA")
    corredor_b = Broker.objects.get(code="CB")
    mercados = [Qualification.Market.ACCIONES, Qualification.Market.CFI, Qualification.Market.FONDOS_MUTUOS]
    nuevas = 0
    for n in range(1, 22):
        nuevas += _crear(corredor_a, f"APP-A{n:02d}", n, mercados[n % 3], 1 + n)
    nuevas += _crear(corredor_b, "APP-B01", 1, Qualification.Market.ACCIONES, 2)
    print(f"Datos de la app listos: {nuevas} calificaciones nuevas.")
    otra = Qualification.objects.get(broker=corredor_b, instrument="APP-B01")
    print(f"Id de la calificación del Corredor B (para probar el 404): {otra.pk}")
