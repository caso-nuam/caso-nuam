"""Conversión de calificaciones a JSON.

Los factores y montos viajan como texto con 8 decimales y punto decimal
(«0.52277431»): así el teléfono no los convierte a coma flotante y no pierde
precisión. El redondeo es el mismo de la web (``redondear``, ROUND_HALF_UP).
"""

from decimal import Decimal

from core.access import GRUPOS_NEGOCIO, roles
from core.calculo import redondear
from core.models import COLUMNAS


def decimal_8(valor: Decimal | None) -> str | None:
    if valor is None:
        return None
    return f"{redondear(valor):.8f}"


def usuario(user) -> dict:
    return {
        "username": user.username,
        "nombre": user.get_full_name(),
        "corredor": {"codigo": user.broker.code, "nombre": user.broker.name} if user.broker else None,
        "roles": sorted(roles(user) & set(GRUPOS_NEGOCIO)),
    }


def _suma_8_19(valores: dict) -> str | None:
    if not valores:
        return None
    return decimal_8(sum((valores.get(col, Decimal("0")) for col in range(8, 20)), Decimal("0")))


def calificacion_resumen(c) -> dict:
    """Fila de la consulta paginada: los mismos datos que la grilla de la web."""
    valores = {f.position: f.value for f in c.factors.all()}
    return {
        "id": c.pk,
        "ejercicio": c.fiscal_year,
        "mercado": c.market,
        "mercado_nombre": c.get_market_display(),
        "instrumento": c.instrument,
        "fecha_pago": c.payment_date.isoformat(),
        "secuencia": c.sequence,
        "numero_dividendo": c.dividend_number,
        "origen": c.origin,
        "origen_nombre": c.get_origin_display(),
        "factores": {str(col): decimal_8(valores.get(col)) for col in COLUMNAS},
        "suma_8_19": _suma_8_19(valores),
    }


def calificacion_detalle(c) -> dict:
    """Detalle con los 30 factores, sus montos y los datos del evento."""
    factores = {f.position: f for f in c.factors.all()}
    datos = calificacion_resumen(c)
    datos.update(
        {
            "descripcion": c.description,
            "valor_historico": f"{c.historical_value:.2f}",
            "isfut": c.isfut,
            "factor_actualizacion": decimal_8(c.update_factor),
            "ultima_modificacion": c.updated_at.isoformat(),
            "detalle_factores": [
                {
                    "columna": col,
                    "monto": decimal_8(factores[col].amount) if col in factores else None,
                    "factor": decimal_8(factores[col].value) if col in factores else None,
                }
                for col in COLUMNAS
            ],
        }
    )
    return datos
