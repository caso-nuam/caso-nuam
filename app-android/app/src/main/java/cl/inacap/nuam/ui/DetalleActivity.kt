package cl.inacap.nuam.ui

import android.os.Bundle
import android.view.View
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.GridLayoutManager
import cl.inacap.nuam.R
import cl.inacap.nuam.databinding.ActivityDetalleBinding
import cl.inacap.nuam.datos.CalificacionDetalle
import cl.inacap.nuam.datos.ClienteApi
import cl.inacap.nuam.datos.Resultado
import cl.inacap.nuam.util.Formato
import com.google.android.material.dialog.MaterialAlertDialogBuilder
import kotlinx.coroutines.launch

/** Detalle de una calificación con sus 30 factores (columnas 8 a 37). Solo lectura. */
class DetalleActivity : PantallaBase() {

    private lateinit var vista: ActivityDetalleBinding

    override fun onCreate(savedInstanceState: Bundle?) {
        activarBordeABorde()
        super.onCreate(savedInstanceState)
        vista = ActivityDetalleBinding.inflate(layoutInflater)
        setContentView(vista.root)
        prepararPantalla(vista.root)
        vista.barra.setNavigationOnClickListener { finish() }
        vista.volver.setOnClickListener { finish() }

        val id = intent.getLongExtra(EXTRA_ID, -1L)
        if (id < 0) {
            finish()
            return
        }
        vista.progreso.visibility = View.VISIBLE
        lifecycleScope.launch {
            if (sesion() == null) {
                irALogin(null)
                return@launch
            }
            val r = ClienteApi.llamar { ClienteApi.servicio().detalle(id) }
            vista.progreso.visibility = View.INVISIBLE
            when (r) {
                is Resultado.Exito -> mostrar(r.datos)
                Resultado.NoEncontrado -> noEncontrada()
                Resultado.SesionVencida -> sesionVencida()
                is Resultado.SinAcceso -> {
                    almacen.borrar()
                    irALogin(r.mensaje)
                }
                Resultado.SinConexion -> mostrarError(getString(R.string.error_sin_conexion))
                is Resultado.ErrorServidor -> mostrarError(getString(R.string.error_servidor, r.codigo))
                else -> mostrarError(getString(R.string.error_servidor, 0))
            }
        }
    }

    private fun mostrar(d: CalificacionDetalle) {
        val descripcion = d.descripcion?.takeIf { it.isNotBlank() } ?: getString(R.string.evento_capital)
        vista.barra.title = d.instrumento
        vista.titulo.text = getString(R.string.titulo_detalle, d.instrumento, descripcion)
        pintarEtiqueta(vista.etiqueta, d.origen, R.string.etiqueta_local_detalle, R.string.etiqueta_oficial_detalle)
        vista.datos.text = getString(
            R.string.detalle_datos,
            d.mercadoNombre,
            d.ejercicio,
            Formato.fecha(d.fechaPago),
            d.secuencia,
            d.numeroDividendo,
        )
        vista.extra.text = getString(
            R.string.detalle_extra,
            getString(if (d.isfut) R.string.si else R.string.no),
            Formato.monto(d.valorHistorico),
            Formato.factor(d.factorActualizacion),
            Formato.fechaHora(d.ultimaModificacion),
        )
        // Con letra grande, una columna; si no, dos (como la grilla de factores de la web).
        val columnas = if (resources.configuration.fontScale >= 1.3f) 1 else 2
        vista.factores.layoutManager = GridLayoutManager(this, columnas)
        vista.factores.adapter = AdaptadorFactores(d.detalleFactores.sortedBy { it.columna })
        vista.suma.text = getString(R.string.suma_factores, Formato.factor(d.suma8a19))
        vista.tarjeta.visibility = View.VISIBLE
    }

    private fun noEncontrada() {
        mostrarError(getString(R.string.no_encontrada_detalle))
        MaterialAlertDialogBuilder(this)
            .setTitle(R.string.no_encontrada_titulo)
            .setMessage(R.string.no_encontrada_detalle)
            .setCancelable(false)
            .setPositiveButton(R.string.aceptar) { _, _ -> finish() }
            .show()
    }

    private fun mostrarError(texto: String) {
        vista.mensaje.text = texto
        vista.mensaje.visibility = View.VISIBLE
    }

    companion object {
        const val EXTRA_ID = "id"
    }
}
