package cl.inacap.nuam.datos

import com.google.gson.annotations.SerializedName

// Modelos de la API JSON de NUAM (/api/v1/). Los factores y montos llegan como
// texto con 8 decimales y se convierten a BigDecimal solo para mostrarlos.

data class LoginPeticion(val username: String, val password: String)

data class LoginRespuesta(val token: String, val expira: String, val usuario: Usuario)

data class Corredor(val codigo: String, val nombre: String)

data class Usuario(
    val username: String,
    val nombre: String?,
    val corredor: Corredor?,
    val roles: List<String>,
)

data class PaginaCalificaciones(
    val count: Int,
    val page: Int,
    @SerializedName("num_pages") val numPages: Int,
    @SerializedName("page_size") val pageSize: Int,
    @SerializedName("filtros_validos") val filtrosValidos: Boolean,
    val results: List<CalificacionResumen>,
)

data class CalificacionResumen(
    val id: Long,
    val ejercicio: Int,
    val mercado: String,
    @SerializedName("mercado_nombre") val mercadoNombre: String,
    val instrumento: String,
    @SerializedName("fecha_pago") val fechaPago: String,
    val secuencia: Long,
    @SerializedName("numero_dividendo") val numeroDividendo: Long,
    val origen: String,
    @SerializedName("origen_nombre") val origenNombre: String,
    val factores: Map<String, String?>,
    @SerializedName("suma_8_19") val suma8a19: String?,
)

data class FactorDetalle(val columna: Int, val monto: String?, val factor: String?)

data class CalificacionDetalle(
    val id: Long,
    val ejercicio: Int,
    @SerializedName("mercado_nombre") val mercadoNombre: String,
    val instrumento: String,
    @SerializedName("fecha_pago") val fechaPago: String,
    val secuencia: Long,
    @SerializedName("numero_dividendo") val numeroDividendo: Long,
    val origen: String,
    @SerializedName("origen_nombre") val origenNombre: String,
    @SerializedName("suma_8_19") val suma8a19: String?,
    val descripcion: String?,
    @SerializedName("valor_historico") val valorHistorico: String?,
    val isfut: Boolean,
    @SerializedName("factor_actualizacion") val factorActualizacion: String?,
    @SerializedName("ultima_modificacion") val ultimaModificacion: String?,
    @SerializedName("detalle_factores") val detalleFactores: List<FactorDetalle>,
)

data class ErrorApi(val detail: String?)
