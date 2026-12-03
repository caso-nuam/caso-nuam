"""PT-01 a PT-03: cálculo de factores con el ejemplo del HDU y sus validaciones."""

from decimal import Decimal

from django.test import SimpleTestCase

from core.calculo import FactorError, a_decimal, calcular_factores, validar_factores
from core.models import COLUMNAS

from .base import MONTOS_HDU


def ceros():
    return {c: Decimal("0") for c in COLUMNAS}


class PT01EjemploHDU(SimpleTestCase):
    def test_factores_del_ejemplo_con_round_half_up(self):
        f = calcular_factores(MONTOS_HDU)
        esperados = {
            8: "0.52277431",
            9: "0.17400052",
            10: "0.00000000",
            11: "0.30322517",  # 0,3032251652… sube con ROUND_HALF_UP
            25: "0.19335488",  # 0,1933548753… sube con ROUND_HALF_UP
            30: "0.04294924",
        }
        for columna, valor in esperados.items():
            self.assertEqual(f[columna], Decimal(valor), f"columna {columna}")

    def test_entrega_30_columnas_y_suma_8_a_19_igual_a_1(self):
        f = calcular_factores(MONTOS_HDU)
        self.assertEqual(sorted(f), list(COLUMNAS))
        self.assertEqual(sum(f[c] for c in range(8, 20)), Decimal("1.00000000"))

    def test_acepta_montos_con_separador_de_miles(self):
        self.assertEqual(a_decimal("192.770.580"), Decimal("192770580"))
        self.assertEqual(a_decimal("1.234,50"), Decimal("1234.50"))
        self.assertEqual(a_decimal("192.770"), Decimal("192770"))  # punto = miles
        self.assertEqual(a_decimal("0,52277431"), Decimal("0.52277431"))

    def test_punto_como_decimal_pide_usar_coma(self):
        for valor in ("0.52277431", "192.77", "1.2.3", "1234.50", "1.234.5", "12.3456"):
            with self.assertRaisesMessage(FactorError, "Los decimales se escriben con coma", msg=valor):
                a_decimal(valor, "Monto col. 8")


class PT02DivisorCero(SimpleTestCase):
    def test_divisor_cero_bloquea_el_calculo(self):
        with self.assertRaisesMessage(FactorError, "suma de los montos de las columnas 8 a 19 es cero"):
            calcular_factores({25: 1000})


class PT03Limites(SimpleTestCase):
    def test_suma_8_a_19_mayor_que_1_se_rechaza(self):
        f = ceros()
        f[8], f[9] = Decimal("0.60000000"), Decimal("0.50000000")
        with self.assertRaisesMessage(FactorError, "no puede superar 1"):
            validar_factores(f)

    def test_factor_mayor_que_1_se_rechaza(self):
        f = ceros()
        f[25] = Decimal("1.10000000")
        with self.assertRaisesMessage(FactorError, "no puede ser mayor que 1"):
            validar_factores(f)

    def test_no_finitos_y_negativos_se_rechazan(self):
        for valor in ("NaN", "Infinity", "-0.1"):
            f = ceros()
            f[8] = valor
            with self.assertRaises(FactorError, msg=valor):
                validar_factores(f)

    def test_mas_de_8_decimales_se_rechaza(self):
        f = ceros()
        f[8] = Decimal("0.123456789")
        with self.assertRaisesMessage(FactorError, "8 decimales"):
            validar_factores(f)

    def test_faltan_columnas(self):
        f = ceros()
        del f[37]
        with self.assertRaisesMessage(FactorError, "Faltan factores"):
            validar_factores(f)


class D01MontosFueraDeCapacidad(SimpleTestCase):
    def test_monto_de_17_digitos_enteros_se_rechaza_con_mensaje(self):
        with self.assertRaisesMessage(FactorError, "Monto col. 8: supera el máximo permitido"):
            calcular_factores({8: "12345678901234567", 9: 1000})

    def test_monto_de_16_digitos_enteros_se_acepta(self):
        factores = calcular_factores({8: "1234567890123456", 9: "1234567890123456"})
        self.assertEqual(factores[8], Decimal("0.50000000"))
