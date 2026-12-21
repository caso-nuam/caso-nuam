package cl.inacap.nuam.ui

import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.os.Bundle
import androidx.activity.result.contract.ActivityResultContracts
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import cl.inacap.nuam.BuildConfig
import cl.inacap.nuam.databinding.ActivitySplashBinding
import cl.inacap.nuam.datos.ClienteApi
import cl.inacap.nuam.datos.Resultado
import kotlinx.coroutines.launch

/** Inicio: si hay una sesión guardada y el servidor la acepta, va directo a la consulta. */
class SplashActivity : PantallaBase() {

    // Si el permiso se niega, se sigue igual: la app mostrará «No se pudo conectar con el servidor».
    private val pedirRedLocal = registerForActivityResult(ActivityResultContracts.RequestPermission()) { continuar() }

    override fun onCreate(savedInstanceState: Bundle?) {
        activarBordeABorde()
        super.onCreate(savedInstanceState)
        val vista = ActivitySplashBinding.inflate(layoutInflater)
        setContentView(vista.root)
        prepararPantalla(vista.root)
        if (savedInstanceState != null) return
        if (faltaPermisoRedLocal()) pedirRedLocal.launch(PERMISO_RED_LOCAL) else continuar()
    }

    /**
     * Solo depuración: desde Android 17 (API 37) conectarse a 10.0.2.2 (el PC visto desde el
     * emulador, una IP de red local) exige ACCESS_LOCAL_NETWORK. El permiso se declara solo en
     * src/debug/AndroidManifest.xml; la versión release no lo pide.
     */
    private fun faltaPermisoRedLocal(): Boolean =
        BuildConfig.DEBUG &&
            Build.VERSION.SDK_INT >= API_RED_LOCAL &&
            ContextCompat.checkSelfPermission(this, PERMISO_RED_LOCAL) != PackageManager.PERMISSION_GRANTED

    private fun continuar() {
        lifecycleScope.launch {
            if (almacen.leer() == null) {
                irALogin(null)
                return@launch
            }
            when (val r = ClienteApi.llamar { ClienteApi.servicio().yo() }) {
                // Sin conexión o error del servidor: la consulta lo muestra y ofrece reintentar.
                is Resultado.Exito, Resultado.SinConexion, is Resultado.ErrorServidor -> irAConsulta()
                is Resultado.SinAcceso -> {
                    almacen.borrar()
                    irALogin(r.mensaje)
                }
                else -> sesionVencida()
            }
        }
    }

    private fun irAConsulta() {
        startActivity(Intent(this, CalificacionesActivity::class.java))
        finish()
    }

    private companion object {
        const val PERMISO_RED_LOCAL = "android.permission.ACCESS_LOCAL_NETWORK"
        const val API_RED_LOCAL = 37
    }
}
