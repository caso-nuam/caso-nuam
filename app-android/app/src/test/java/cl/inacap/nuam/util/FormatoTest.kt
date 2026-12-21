package cl.inacap.nuam.util

import org.junit.Assert.assertEquals
import org.junit.Test

class FormatoTest {
    @Test
    fun factorConservaOchoDecimalesExactos() {
        assertEquals("0,52277431", Formato.factor("0.52277431"))
        assertEquals("1,00000000", Formato.factor("1.00000000"))
        // Un double perdería precisión aquí; BigDecimal no.
        assertEquals("0,10000000", Formato.factor("0.10000000"))
    }

    @Test
    fun factorRedondeaHaciaArribaEnLaMitad() {
        assertEquals("0,12345679", Formato.factor("0.123456785"))
    }

    @Test
    fun valoresNulosSeMuestranComoGuion() {
        assertEquals("—", Formato.factor(null))
        assertEquals("—", Formato.monto(""))
    }

    @Test
    fun montoComoLaWebConMilesYComa() {
        // floatformat "-2g" de la web: miles con punto y decimales solo si no son cero.
        assertEquals("192.770.580", Formato.monto("192770580.00000000"))
        assertEquals("1.234,50", Formato.monto("1234.50000000"))
        assertEquals("0", Formato.monto("0.00000000"))
        assertEquals("-15.837.333,01", Formato.monto("-15837333.005"))
    }

    @Test
    fun ejemploDelHduConComaYOchoDecimales() {
        val esperados = mapOf(
            "0.52277431" to "0,52277431",
            "0.17400052" to "0,17400052",
            "0.30322517" to "0,30322517",
            "0.19335488" to "0,19335488",
            "0.04294924" to "0,04294924",
        )
        esperados.forEach { (api, pantalla) -> assertEquals(pantalla, Formato.factor(api)) }
    }

    @Test
    fun bigDecimalNoPierdePrecisionComoDouble() {
        // 0,1 + 0,2 con double da 0,30000000000000004; con BigDecimal es exacto.
        val suma = Formato.decimal("0.10000000").add(Formato.decimal("0.20000000"))
        assertEquals("0,30000000", Formato.factor(suma.toPlainString()))
        assertEquals(0, Formato.decimal("0.30000000").compareTo(suma))
        // Un número con más dígitos de los que caben en un double se conserva entero.
        assertEquals("12345678901234567,12345679", Formato.factor("12345678901234567.123456789"))
    }

    @Test
    fun fechaEnFormatoChileno() {
        assertEquals("15-05-2026", Formato.fecha("2026-05-15"))
    }

    @Test
    fun fechaHoraEnHoraDeChileComoLaWeb() {
        // En diciembre Chile continental usa UTC-3.
        assertEquals("20-12-2026 01:47:44", Formato.fechaHora("2026-12-20T04:47:44.837081+00:00"))
        assertEquals("—", Formato.fechaHora(null))
    }
}
