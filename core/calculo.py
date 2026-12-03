"""Servicio de cálculo y validación de factores (HU-02, RF-10, RF-21).

Regla del HDU: factor(n) = monto(n) / suma de montos de las columnas 8 a 19,
para n entre 8 y 37, redondeado al octavo decimal con ROUND_HALF_UP.
El mismo servicio se usa en el ingreso manual y en la carga de montos.
"""

import re
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal, InvalidOperation

from .models import COLUMNAS, COLUMNAS_DISTRIBUCION

OCHO_DECIMALES = Decimal("0.00000001")
UNO = Decimal("1")
# Capacidad del monto en la base (Factor.amount): 16 dígitos enteros (D-01)
# y 8 decimales, para guardar exactamente el monto usado en el cálculo (D-05).
MAX_ENTEROS_MONTO = 16
MAX_DECIMALES_MONTO = 8
# Regla de ingreso para el usuario (pantalla y CSV): máximo 2 decimales (D-05).
MAX_DECIMALES_INGRESO = 2


class FactorError(ValueError):
    """Error de negocio con un mensaje apto para mostrar al usuario."""


# Formato chileno: coma decimal y punto solo como separador de miles en
# grupos de tres (192.770.580 o 1.234,56). Un punto en otra posición se
# rechaza con un mensaje claro en vez de adivinar si es decimal o de miles.
MILES_CON_PUNTO = re.compile(r"\d{1,3}(\.\d{3})+(,\d+)?")


def a_decimal(valor, campo: str = "valor") -> Decimal:
    """Convierte desde texto o número sin pasar por float."""
    if isinstance(valor, Decimal):
        numero = valor
    elif isinstance(valor, int):
        numero = Decimal(valor)
    else:
        texto = str(valor).strip().replace(" ", "")
        if "." in texto:
            if not MILES_CON_PUNTO.fullmatch(texto.lstrip("-")):
                raise FactorError(
                    f"{campo}: «{valor}» usa punto. Los decimales se escriben con coma (por ejemplo 0,52277431 "
                    "o 1234,50); el punto solo se acepta como separador de miles (por ejemplo 192.770.580)."
                )
            texto = texto.replace(".", "")
        texto = texto.replace(",", ".")
        try:
            numero = Decimal(texto or "0")
        except InvalidOperation as exc:
            raise FactorError(f"{campo}: «{valor}» no es un número válido.") from exc
    if not numero.is_finite():
        raise FactorError(f"{campo}: el valor debe ser finito.")
    if numero < 0:
        raise FactorError(f"{campo}: el valor no puede ser negativo.")
    return numero


def validar_monto(numero: Decimal, campo: str) -> Decimal:
    """D-01: rechaza un monto que no cabe en la base antes de intentar grabarlo.

    Sin esta validación, un monto de más de 16 dígitos enteros llegaba al
    guardado y producía un error 500.
    """
    entero = abs(numero).to_integral_value(rounding=ROUND_DOWN)
    digitos = len(entero.as_tuple().digits) if entero else 0
    if digitos > MAX_ENTEROS_MONTO:
        raise FactorError(
            f"{campo}: supera el máximo permitido. Ingrese un monto de hasta {MAX_ENTEROS_MONTO} dígitos enteros."
        )
    if numero.as_tuple().exponent < -MAX_DECIMALES_MONTO:
        raise FactorError(f"{campo}: admite como máximo {MAX_DECIMALES_MONTO} decimales.")
    return numero


def validar_decimales_ingreso(numero: Decimal, campo: str) -> Decimal:
    """D-05: el usuario ingresa montos con 2 decimales como máximo.

    Se aplica en la pantalla de ingreso y en la carga CSV, y bloquea el
    cálculo y el grabado hasta que se corrija. La base admite más decimales
    para que el monto guardado sea exactamente el usado en el cálculo.
    """
    if numero.as_tuple().exponent < -MAX_DECIMALES_INGRESO:
        raise FactorError(
            f"{campo}: admite como máximo {MAX_DECIMALES_INGRESO} decimales (por ejemplo 1.234,56). "
            "Corrija el monto para poder calcular y grabar."
        )
    return numero


def redondear(valor: Decimal) -> Decimal:
    return valor.quantize(OCHO_DECIMALES, rounding=ROUND_HALF_UP)


def calcular_factores(montos: dict) -> dict:
    """Recibe {columna: monto} y devuelve {columna: factor} para las 30 columnas.

    Columnas sin monto se consideran cero. Lanza FactorError si el divisor es
    cero o si el resultado incumple las reglas de validación.
    """
    normalizados = {}
    for columna in COLUMNAS:
        campo = f"Monto col. {columna}"
        normalizados[columna] = validar_monto(a_decimal(montos.get(columna, 0), campo), campo)
    divisor = sum((normalizados[c] for c in COLUMNAS_DISTRIBUCION), Decimal("0"))
    if divisor == 0:
        raise FactorError("La suma de los montos de las columnas 8 a 19 es cero: no se pueden calcular factores.")
    factores = {c: redondear(normalizados[c] / divisor) for c in COLUMNAS}
    validar_factores(factores)
    return factores


def validar_factores(factores: dict) -> Decimal:
    """Valida las 30 columnas y devuelve la suma de los factores 8 a 19.

    Reglas: columnas 8 a 37 completas, cada factor finito, no negativo, con
    ocho decimales como máximo y ≤ 1, y suma 8 a 19 ≤ 1. No ajusta valores.
    """
    faltantes = [c for c in COLUMNAS if c not in factores]
    if faltantes:
        raise FactorError(f"Faltan factores de las columnas {', '.join(map(str, faltantes))}.")
    sobrantes = [c for c in factores if c not in COLUMNAS]
    if sobrantes:
        raise FactorError(f"Columnas fuera del rango 8 a 37: {', '.join(map(str, sobrantes))}.")
    for columna in COLUMNAS:
        valor = a_decimal(factores[columna], f"Factor col. {columna}")
        if valor != redondear(valor):
            raise FactorError(f"Factor col. {columna}: admite como máximo 8 decimales.")
        if valor > UNO:
            raise FactorError(f"Factor col. {columna}: no puede ser mayor que 1.")
        factores[columna] = valor
    suma = sum((factores[c] for c in COLUMNAS_DISTRIBUCION), Decimal("0"))
    if suma > UNO:
        raise FactorError(f"La suma de los factores 8 a 19 es {formato(suma)} y no puede superar 1.")
    return suma


def formato(valor: Decimal) -> str:
    """Muestra un factor con 8 decimales y coma decimal."""
    return f"{redondear(valor):.8f}".replace(".", ",")
