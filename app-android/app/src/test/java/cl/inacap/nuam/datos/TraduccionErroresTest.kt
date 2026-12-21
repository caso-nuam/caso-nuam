package cl.inacap.nuam.datos

import org.junit.Assert.assertEquals
import org.junit.Test

class TraduccionErroresTest {
    @Test
    fun cadaCodigoHttpTieneSuCaso() {
        assertEquals(Resultado.CredencialesInvalidas("x"), ClienteApi.traducir(400, "x"))
        // 400 sin JSON (por ejemplo, host no permitido en Django): no se culpa a la clave.
        assertEquals(Resultado.ErrorServidor(400), ClienteApi.traducir(400, null))
        assertEquals(Resultado.SesionVencida, ClienteApi.traducir(401, null))
        assertEquals(Resultado.SinAcceso("Su perfil no tiene acceso a esta operación."), ClienteApi.traducir(403, null))
        assertEquals(Resultado.NoEncontrado, ClienteApi.traducir(404, null))
        assertEquals(Resultado.Bloqueado, ClienteApi.traducir(429, null))
        assertEquals(Resultado.ErrorServidor(500), ClienteApi.traducir(500, null))
    }
}
