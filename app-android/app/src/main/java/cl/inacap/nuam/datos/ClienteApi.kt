package cl.inacap.nuam.datos

import android.content.Context
import cl.inacap.nuam.BuildConfig
import com.google.gson.Gson
import okhttp3.OkHttpClient
import retrofit2.Response
import retrofit2.Retrofit
import retrofit2.converter.gson.GsonConverterFactory
import java.io.IOException
import java.util.concurrent.TimeUnit

/** Resultado de una llamada a la API, ya traducido a los casos que la app muestra. */
sealed class Resultado<out T> {
    data class Exito<T>(val datos: T) : Resultado<T>()
    data class CredencialesInvalidas(val mensaje: String) : Resultado<Nothing>()
    data object SesionVencida : Resultado<Nothing>()
    data class SinAcceso(val mensaje: String) : Resultado<Nothing>()
    data object NoEncontrado : Resultado<Nothing>()
    data object Bloqueado : Resultado<Nothing>()
    data object SinConexion : Resultado<Nothing>()
    data class ErrorServidor(val codigo: Int) : Resultado<Nothing>()
}

object ClienteApi {
    private val gson = Gson()

    @Volatile
    private var servicio: ServicioApi? = null

    fun servicio(context: Context): ServicioApi = servicio ?: synchronized(this) {
        servicio ?: crear(AlmacenToken(context)).also { servicio = it }
    }

    private fun crear(almacen: AlmacenToken): ServicioApi {
        val http = OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(20, TimeUnit.SECONDS)
            .addInterceptor { cadena ->
                val peticion = cadena.request().newBuilder()
                    .header("Accept", "application/json")
                    // Con esta cabecera, django-axes responde el bloqueo en JSON (429).
                    .header("X-Requested-With", "XMLHttpRequest")
                if (!cadena.request().url.encodedPath.endsWith("/auth/login/")) {
                    almacen.token()?.let { peticion.header("Authorization", "Token $it") }
                }
                cadena.proceed(peticion.build())
            }
            .build()
        return Retrofit.Builder()
            .baseUrl(BuildConfig.API_BASE_URL)
            .client(http)
            .addConverterFactory(GsonConverterFactory.create(gson))
            .build()
            .create(ServicioApi::class.java)
    }

    /** Ejecuta la llamada y traduce el código HTTP; nunca lanza excepciones de red a la pantalla. */
    suspend fun <T> llamar(bloque: suspend () -> Response<T>): Resultado<T> {
        val respuesta = try {
            bloque()
        } catch (e: IOException) {
            return Resultado.SinConexion
        }
        if (respuesta.isSuccessful) {
            @Suppress("UNCHECKED_CAST")
            return Resultado.Exito(respuesta.body() ?: Unit as T)
        }
        val detalle = try {
            gson.fromJson(respuesta.errorBody()?.charStream(), ErrorApi::class.java)?.detail
        } catch (e: Exception) {
            null
        }
        return traducir(respuesta.code(), detalle)
    }

    fun traducir(codigo: Int, detalle: String?): Resultado<Nothing> = when (codigo) {
        400 -> Resultado.CredencialesInvalidas(detalle ?: "Usuario o contraseña incorrectos.")
        401 -> Resultado.SesionVencida
        403 -> Resultado.SinAcceso(detalle ?: "Su perfil no tiene acceso a esta operación.")
        404 -> Resultado.NoEncontrado
        429 -> Resultado.Bloqueado
        else -> Resultado.ErrorServidor(codigo)
    }
}
