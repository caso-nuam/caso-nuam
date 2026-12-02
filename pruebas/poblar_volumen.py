"""Puebla la base con calificaciones ficticias para PT-11b (solo bases de prueba).

Uso: python manage.py shell < pruebas/poblar_volumen.py
Completa hasta 10.000 calificaciones: mitad locales del Corredor A y mitad del
Corredor B, cada una con sus 30 factores (los del ejemplo del HDU).
"""

from datetime import date
from decimal import Decimal

from django.db import transaction

from core.models import COLUMNAS, Broker, Factor, Qualification

META = 10_000
HDU = {8: "0.52277431", 9: "0.17400052", 11: "0.30322517", 25: "0.19335488", 30: "0.04294924"}
faltan = META - Qualification.objects.count()
corredores = list(Broker.objects.order_by("code")[:2])
with transaction.atomic():
    nuevas = [
        Qualification(
            broker=corredores[i % 2],
            origin="LOCAL",
            source="SISTEMA",
            fiscal_year=2025,
            market="ACN",
            instrument=f"VOL-{i:05d}",
            payment_date=date(2025, 1 + i % 12, 1 + i % 28),
            sequence=30000 + i,
            dividend_number=1,
            description="Volumen ficticio PT-11",
        )
        for i in range(max(faltan, 0))
    ]
    Qualification.objects.bulk_create(nuevas, batch_size=2000)
    Factor.objects.bulk_create(
        [Factor(qualification=q, position=c, value=Decimal(HDU.get(c, "0"))) for q in nuevas for c in COLUMNAS],
        batch_size=5000,
    )
print("Calificaciones en la base:", Qualification.objects.count(), "· factores:", Factor.objects.count())
