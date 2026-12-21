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
    fun montoConDosDecimales() {
        assertEquals("192770580,00", Formato.monto("192770580.00000000"))
    }

    @Test
    fun fechaEnFormatoChileno() {
        assertEquals("15-05-2026", Formato.fecha("2026-05-15"))
    }
}
