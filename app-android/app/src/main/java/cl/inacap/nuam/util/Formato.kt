package cl.inacap.nuam.util

import java.math.BigDecimal
import java.math.RoundingMode
import java.text.SimpleDateFormat
import java.util.Locale
import java.util.TimeZone

/** Formatos de pantalla, iguales a los de la web (coma decimal, fechas dd-mm-aaaa). */
object Formato {
    private const val SIN_VALOR = "—"
    private val ZONA_WEB: TimeZone = TimeZone.getTimeZone("America/Santiago")

    /** «0.52277431» → «0,52277431». Siempre 8 decimales con ROUND_HALF_UP; nunca pasa por double. */
    fun factor(texto: String?): String {
        if (texto.isNullOrBlank()) return SIN_VALOR
        return decimal(texto).setScale(8, RoundingMode.HALF_UP).toPlainString().replace('.', ',')
    }

    /** Lee un número de la API como BigDecimal (la API siempre usa punto). */
    fun decimal(texto: String): BigDecimal = BigDecimal(texto.trim())

    /**
     * Monto como lo muestra la web (floatformat «-2g»): separador de miles con punto,
     * coma decimal y los decimales solo si no son cero. «192770580.00000000» → «192.770.580».
     */
    fun monto(texto: String?): String {
        if (texto.isNullOrBlank()) return SIN_VALOR
        val valor = decimal(texto).setScale(2, RoundingMode.HALF_UP)
        val negativo = valor.signum() < 0
        val plano = valor.abs().toPlainString()
        val entero = plano.substringBefore('.')
        val decimales = plano.substringAfter('.', "00")
        val conMiles = entero.reversed().chunked(3).joinToString(".").reversed()
        val cuerpo = if (decimales == "00") conMiles else "$conMiles,$decimales"
        return if (negativo) "-$cuerpo" else cuerpo
    }

    /** «2026-05-15» → «15-05-2026». */
    fun fecha(iso: String): String {
        val partes = iso.take(10).split("-")
        return if (partes.size == 3) "${partes[2]}-${partes[1]}-${partes[0]}" else iso
    }

    /**
     * «2026-12-21T04:25:59.123456+00:00» → «21-12-2026 01:25:59», en la hora de Chile como la
     * web (TIME_ZONE America/Santiago). Si no se puede leer, devuelve el texto tal cual.
     */
    fun fechaHora(iso: String?): String {
        if (iso.isNullOrBlank()) return SIN_VALOR
        val sinFraccion = iso.replace(Regex("\\.\\d+"), "").replace(Regex("Z$"), "+00:00")
        return try {
            val entrada = SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ssXXX", Locale.ROOT)
            val salida = SimpleDateFormat("dd-MM-yyyy HH:mm:ss", Locale.ROOT).apply { timeZone = ZONA_WEB }
            salida.format(entrada.parse(sinFraccion)!!)
        } catch (e: Exception) {
            iso
        }
    }
}
