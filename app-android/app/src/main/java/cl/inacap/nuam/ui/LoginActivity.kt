package cl.inacap.nuam.ui

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.view.inputmethod.EditorInfo
import androidx.core.content.ContextCompat
import androidx.lifecycle.lifecycleScope
import cl.inacap.nuam.R
import cl.inacap.nuam.databinding.ActivityLoginBinding
import cl.inacap.nuam.datos.ClienteApi
import cl.inacap.nuam.datos.LoginPeticion
import cl.inacap.nuam.datos.Resultado
import kotlinx.coroutines.launch

/** Inicio de sesión contra POST /api/v1/auth/login/. */
class LoginActivity : PantallaBase() {

    private lateinit var vista: ActivityLoginBinding

    override fun onCreate(savedInstanceState: Bundle?) {
        activarBordeABorde()
        super.onCreate(savedInstanceState)
        vista = ActivityLoginBinding.inflate(layoutInflater)
        setContentView(vista.root)
        prepararPantalla(vista.root)

        intent.getStringExtra(EXTRA_MENSAJE)?.let { mostrarMensaje(it, intent.getBooleanExtra(EXTRA_INFORMATIVO, false)) }
        vista.ingresar.setOnClickListener { ingresar() }
        vista.contrasena.setOnEditorActionListener { _, accion, _ ->
            if (accion == EditorInfo.IME_ACTION_DONE) {
                ingresar()
                true
            } else {
                false
            }
        }
    }

    private fun ingresar() {
        val usuario = vista.usuario.text?.toString()?.trim().orEmpty()
        val contrasena = vista.contrasena.text?.toString().orEmpty()
        if (usuario.isEmpty() || contrasena.isEmpty()) {
            mostrarMensaje(getString(R.string.error_campos_vacios))
            return
        }
        ocupado(true)
        lifecycleScope.launch {
            val r = ClienteApi.llamar { ClienteApi.servicio().login(LoginPeticion(usuario, contrasena)) }
            if (r is Resultado.Exito) {
                almacen.guardar(r.datos.token, r.datos.usuario)
                startActivity(Intent(this@LoginActivity, CalificacionesActivity::class.java))
                finish()
                return@launch
            }
            ocupado(false)
            vista.contrasena.text = null
            mostrarMensaje(
                when (r) {
                    is Resultado.CredencialesInvalidas -> r.mensaje
                    is Resultado.SinAcceso -> r.mensaje
                    Resultado.Bloqueado -> getString(R.string.error_bloqueado)
                    Resultado.SinConexion -> getString(R.string.error_sin_conexion)
                    is Resultado.ErrorServidor -> getString(R.string.error_servidor, r.codigo)
                    else -> getString(R.string.error_credenciales)
                },
            )
        }
    }

    private fun ocupado(si: Boolean) {
        vista.ingresar.isEnabled = !si
        vista.usuario.isEnabled = !si
        vista.contrasena.isEnabled = !si
        vista.progreso.visibility = if (si) View.VISIBLE else View.INVISIBLE
    }

    private fun mostrarMensaje(texto: String, informativo: Boolean = false) {
        vista.mensaje.text = texto
        vista.mensaje.setBackgroundResource(if (informativo) R.drawable.fondo_mensaje_exito else R.drawable.fondo_mensaje_error)
        vista.mensaje.setTextColor(ContextCompat.getColor(this, if (informativo) R.color.exito else R.color.peligro))
        vista.mensaje.visibility = View.VISIBLE
    }

    companion object {
        const val EXTRA_MENSAJE = "mensaje"
        const val EXTRA_INFORMATIVO = "informativo"
    }
}
