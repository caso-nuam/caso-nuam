package cl.inacap.nuam.datos

import cl.inacap.nuam.util.Formato
import com.google.gson.Gson
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test
import java.math.BigDecimal

/**
 * Lee respuestas reales de la API (capturadas del servidor local con los datos ficticios de
 * seed_demo y app-android/demo/datos_demo.py) con el mismo Gson que usa Retrofit.
 */
class LecturaJsonTest {
    private val gson = Gson()

    private fun recurso(nombre: String): String =
        javaClass.classLoader!!.getResourceAsStream(nombre)!!.reader(Charsets.UTF_8).readText()

    @Test
    fun leeLaPaginaDeCalificaciones() {
        val p = gson.fromJson(recurso("calificaciones_pagina2.json"), PaginaCalificaciones::class.java)
        assertEquals(22, p.count)
        assertEquals(2, p.page)
        assertEquals(2, p.numPages)
        assertEquals(15, p.pageSize)
        assertTrue(p.filtrosValidos)
        val c = p.results.first()
        assertEquals("LOCAL", c.origen)
        assertEquals(30, c.factores.size)
        assertEquals((8..37).map { it.toString() }.toSet(), c.factores.keys)
        // Los factores llegan como texto: se leen con BigDecimal, nunca como double.
        assertEquals(BigDecimal("0.52277431"), Formato.decimal(c.factores["8"]!!))
    }

    @Test
    fun leeElDetalleDelEjemploDelHdu() {
        val d = gson.fromJson(recurso("detalle_hdu.json"), CalificacionDetalle::class.java)
        assertEquals("INSTR-A", d.instrumento)
        assertEquals("OFICIAL", d.origen)
        assertEquals(30, d.detalleFactores.size)
        assertEquals((8..37).toList(), d.detalleFactores.map { it.columna })
        val porColumna = d.detalleFactores.associateBy { it.columna }
        assertEquals("0,52277431", Formato.factor(porColumna[8]!!.factor))
        assertEquals("0,17400052", Formato.factor(porColumna[9]!!.factor))
        assertEquals("0,30322517", Formato.factor(porColumna[11]!!.factor))
        assertEquals("0,19335488", Formato.factor(porColumna[25]!!.factor))
        assertEquals("0,04294924", Formato.factor(porColumna[30]!!.factor))
        assertEquals("192.770.580", Formato.monto(porColumna[8]!!.monto))
        assertEquals("1,00000000", Formato.factor(d.suma8a19))
        // La suma de F8 a F19 calculada en el teléfono con BigDecimal coincide con la del servidor.
        val suma = (8..19).map { Formato.decimal(porColumna[it]!!.factor!!) }.fold(BigDecimal.ZERO, BigDecimal::add)
        assertEquals(0, suma.compareTo(Formato.decimal(d.suma8a19!!)))
    }

    @Test
    fun leeElErrorDeLaApi() {
        val e = gson.fromJson("""{"detail":"Su perfil no tiene acceso a la aplicación móvil."}""", ErrorApi::class.java)
        assertEquals("Su perfil no tiene acceso a la aplicación móvil.", e.detail)
    }
}
