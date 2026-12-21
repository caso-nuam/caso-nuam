package cl.inacap.nuam.util

import java.math.BigDecimal
import java.math.RoundingMode

/** Formatos de pantalla, iguales a los de la web. */
object Formato {
    private const val SIN_VALOR = "—"

    /** «0.52277431» → «0,52277431». Siempre 8 decimales con ROUND_HALF_UP; nunca pasa por double. */
    fun factor(texto: String?): String {
        if (texto.isNullOrBlank()) return SIN_VALOR
        return BigDecimal(texto).setScale(8, RoundingMode.HALF_UP).toPlainString().replace('.', ',')
    }

    /** Monto con 2 decimales, como lo muestra la web. */
    fun monto(texto: String?): String {
        if (texto.isNullOrBlank()) return SIN_VALOR
        return BigDecimal(texto).setScale(2, RoundingMode.HALF_UP).toPlainString().replace('.', ',')
    }

    /** «2026-05-15» → «15-05-2026». */
    fun fecha(iso: String): String {
        val partes = iso.take(10).split("-")
        return if (partes.size == 3) "${partes[2]}-${partes[1]}-${partes[0]}" else iso
    }
}
