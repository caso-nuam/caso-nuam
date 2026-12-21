package cl.inacap.nuam.ui

import android.content.Intent
import android.graphics.Color
import android.view.View
import androidx.activity.SystemBarStyle
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.updatePadding
import cl.inacap.nuam.R
import cl.inacap.nuam.datos.AlmacenToken
import cl.inacap.nuam.datos.SesionActual
import cl.inacap.nuam.datos.SesionGuardada

/** Comportamiento común de las pantallas: bordes del sistema, franja de prototipo y sesión. */
abstract class PantallaBase : AppCompatActivity() {

    protected val almacen by lazy { AlmacenToken(this) }

    /** Llamar antes de setContentView: la franja oscura queda bajo la barra de estado. */
    protected fun activarBordeABorde() {
        enableEdgeToEdge(
            statusBarStyle = SystemBarStyle.dark(Color.TRANSPARENT),
            navigationBarStyle = SystemBarStyle.light(Color.TRANSPARENT, Color.TRANSPARENT),
        )
    }

    /** Ajusta los márgenes a la barra de estado, la de navegación y el teclado. */
    protected fun prepararPantalla(raiz: View) {
        val franja = raiz.findViewById<View>(R.id.franja)
        val arribaOriginal = franja.paddingTop
        ViewCompat.setOnApplyWindowInsetsListener(raiz) { vista, insets ->
            val barras = insets.getInsets(WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.displayCutout())
            val teclado = insets.getInsets(WindowInsetsCompat.Type.ime())
            franja.updatePadding(top = arribaOriginal + barras.top)
            vista.updatePadding(left = barras.left, right = barras.right, bottom = maxOf(barras.bottom, teclado.bottom))
            WindowInsetsCompat.CONSUMED
        }
    }

    /** Sesión en memoria o, si el sistema cerró el proceso, la guardada. Null = hay que ingresar. */
    protected suspend fun sesion(): SesionGuardada? = SesionActual.sesion ?: almacen.leer()

    protected fun irALogin(mensaje: String?, informativo: Boolean = false) {
        startActivity(
            Intent(this, LoginActivity::class.java)
                .putExtra(LoginActivity.EXTRA_MENSAJE, mensaje)
                .putExtra(LoginActivity.EXTRA_INFORMATIVO, informativo)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK),
        )
        finish()
    }

    protected suspend fun sesionVencida() {
        almacen.borrar()
        irALogin(getString(R.string.sesion_vencida))
    }
}
