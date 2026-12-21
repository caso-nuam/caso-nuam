package cl.inacap.nuam.datos

import retrofit2.Response
import retrofit2.http.Body
import retrofit2.http.GET
import retrofit2.http.POST
import retrofit2.http.Path
import retrofit2.http.Query

/** Endpoints de la API de NUAM. El corredor nunca se envía: el servidor lo toma del token. */
interface ServicioApi {
    @POST("auth/login/")
    suspend fun login(@Body peticion: LoginPeticion): Response<LoginRespuesta>

    @POST("auth/logout/")
    suspend fun logout(): Response<Unit>

    @GET("yo/")
    suspend fun yo(): Response<Usuario>

    @GET("calificaciones/")
    suspend fun calificaciones(
        @Query("page") pagina: Int,
        @Query("mercado") mercado: String?,
        @Query("origen") origen: String?,
        @Query("ejercicio") ejercicio: String?,
        @Query("instrumento") instrumento: String?,
    ): Response<PaginaCalificaciones>

    @GET("calificaciones/{id}/")
    suspend fun detalle(@Path("id") id: Long): Response<CalificacionDetalle>
}
