package cl.inacap.nuam.ui

import android.content.Intent
import android.os.Bundle
import android.view.View
import android.view.inputmethod.EditorInfo
import android.widget.ArrayAdapter
import androidx.lifecycle.lifecycleScope
import androidx.recyclerview.widget.LinearLayoutManager
import cl.inacap.nuam.R
import cl.inacap.nuam.databinding.ActivityCalificacionesBinding
import cl.inacap.nuam.databinding.IncludePaginacionBinding
import cl.inacap.nuam.datos.ClienteApi
import cl.inacap.nuam.datos.PaginaCalificaciones
import cl.inacap.nuam.datos.Resultado
import com.google.android.material.dialog.MaterialAlertDialogBuilder
import kotlinx.coroutines.launch

/** Consulta paginada (15 por página) con los mismos filtros de la web. Solo lectura. */
class CalificacionesActivity : PantallaBase() {

    private lateinit var vista: ActivityCalificacionesBinding
    private val adaptador = AdaptadorCalificaciones { abrirDetalle(it) }
    private var pagina = 1

    // Mismas opciones y códigos que FiltroForm de la web (core/forms.py).
    private val mercados = listOf("", "ACN", "CFI", "FM")
    private val nombresMercado = mapOf("ACN" to "Acciones", "CFI" to "CFI", "FM" to "Fondos mutuos")
    private val origenes = listOf("" to "", "OFICIAL" to "Oficial (Bolsa)", "LOCAL" to "Local (corredor)")
    private var mercado = ""
    private var origen = ""

    override fun onCreate(savedInstanceState: Bundle?) {
        activarBordeABorde()
        super.onCreate(savedInstanceState)
        vista = ActivityCalificacionesBinding.inflate(layoutInflater)
        setContentView(vista.root)
        prepararPantalla(vista.root)

        savedInstanceState?.let {
            pagina = it.getInt(ESTADO_PAGINA, 1)
            mercado = it.getString(ESTADO_MERCADO, "")
            origen = it.getString(ESTADO_ORIGEN, "")
        }

        vista.lista.layoutManager = LinearLayoutManager(this)
        vista.lista.adapter = adaptador
        prepararFiltros()
        vista.barra.inflateMenu(R.menu.menu_calificaciones)
        vista.barra.setOnMenuItemClickListener {
            if (it.itemId == R.id.accion_cerrar_sesion) confirmarCierre()
            true
        }
        vista.buscar.setOnClickListener { buscar() }
        vista.limpiar.setOnClickListener { limpiar() }
        vista.reintentar.setOnClickListener { cargar() }
        listOf(vista.pagArriba, vista.pagAbajo).forEach { pag ->
            // Ocultos hasta tener la primera respuesta: no se muestran botones que aún no hacen nada.
            pag.root.visibility = View.GONE
            pag.anterior.setOnClickListener { irAPagina(pagina - 1) }
            pag.siguiente.setOnClickListener { irAPagina(pagina + 1) }
        }

        lifecycleScope.launch {
            val sesion = sesion()
            if (sesion == null) {
                irALogin(null)
                return@launch
            }
            vista.barra.subtitle = getString(R.string.subtitulo_sesion, sesion.corredor ?: "—", sesion.usuario)
            cargar()
        }
    }

    override fun onSaveInstanceState(outState: Bundle) {
        super.onSaveInstanceState(outState)
        outState.putInt(ESTADO_PAGINA, pagina)
        outState.putString(ESTADO_MERCADO, mercado)
        outState.putString(ESTADO_ORIGEN, origen)
    }

    private fun prepararFiltros() {
        val todos = getString(R.string.todos)
        val etiquetasMercado = mercados.map { nombresMercado[it] ?: todos }
        val etiquetasOrigen = origenes.map { (codigo, nombre) -> if (codigo.isEmpty()) todos else nombre }
        vista.mercado.setAdapter(ArrayAdapter(this, android.R.layout.simple_list_item_1, etiquetasMercado))
        vista.origen.setAdapter(ArrayAdapter(this, android.R.layout.simple_list_item_1, etiquetasOrigen))
        vista.mercado.setText(etiquetasMercado[mercados.indexOf(mercado).coerceAtLeast(0)], false)
        vista.origen.setText(etiquetasOrigen[origenes.indexOfFirst { it.first == origen }.coerceAtLeast(0)], false)
        vista.mercado.setOnItemClickListener { _, _, posicion, _ -> mercado = mercados[posicion] }
        vista.origen.setOnItemClickListener { _, _, posicion, _ -> origen = origenes[posicion].first }
        vista.instrumento.setOnEditorActionListener { _, accion, _ ->
            if (accion == EditorInfo.IME_ACTION_SEARCH) {
                buscar()
                true
            } else {
                false
            }
        }
    }

    private fun buscar() {
        pagina = 1
        cargar()
    }

    private fun limpiar() {
        mercado = ""
        origen = ""
        vista.ejercicio.text = null
        vista.instrumento.text = null
        vista.campoEjercicio.error = null
        prepararFiltros()
        buscar()
    }

    private fun irAPagina(nueva: Int) {
        pagina = nueva
        cargar()
        vista.desplazamiento.post { vista.desplazamiento.smoothScrollTo(0, vista.pagArriba.root.top) }
    }

    /** Valida el ejercicio igual que la web (2000 a 2100); el servidor valida de nuevo. */
    private fun ejercicioValido(): String? {
        val texto = vista.ejercicio.text?.toString()?.trim().orEmpty()
        val numero = texto.toIntOrNull()
        val valido = texto.isEmpty() || (numero != null && numero in 2000..2100)
        vista.campoEjercicio.error = if (valido) null else getString(R.string.error_ejercicio)
        return if (valido) texto else null
    }

    private fun cargar() {
        val ejercicio = ejercicioValido() ?: return
        val instrumento = vista.instrumento.text?.toString()?.trim().orEmpty()
        ocupado(true)
        lifecycleScope.launch {
            val r = ClienteApi.llamar {
                ClienteApi.servicio().calificaciones(
                    pagina,
                    mercado.ifEmpty { null },
                    origen.ifEmpty { null },
                    ejercicio.ifEmpty { null },
                    instrumento.ifEmpty { null },
                )
            }
            ocupado(false)
            when (r) {
                is Resultado.Exito -> mostrar(r.datos)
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

    private fun mostrar(p: PaginaCalificaciones) {
        pagina = p.page
        vista.reintentar.visibility = View.GONE
        adaptador.mostrar(p.results)
        val mensaje = when {
            !p.filtrosValidos -> getString(R.string.error_filtros)
            p.results.isEmpty() -> getString(R.string.sin_resultados)
            else -> null
        }
        vista.mensaje.text = mensaje
        vista.mensaje.visibility = if (mensaje == null) View.GONE else View.VISIBLE
        paginador(vista.pagArriba, p, arriba = true, hayDatos = mensaje == null)
        paginador(vista.pagAbajo, p, arriba = false, hayDatos = mensaje == null)
    }

    /** Igual que _paginacion.html: con una sola página solo se muestra el total, una vez y arriba. */
    private fun paginador(pag: IncludePaginacionBinding, p: PaginaCalificaciones, arriba: Boolean, hayDatos: Boolean) {
        val total = resources.getQuantityString(R.plurals.registros_encontrados, p.count, p.count)
        if (!hayDatos || (p.numPages <= 1 && !arriba)) {
            pag.root.visibility = View.GONE
            return
        }
        pag.root.visibility = View.VISIBLE
        if (p.numPages <= 1) {
            pag.estado.text = total
            pag.anterior.visibility = View.GONE
            pag.siguiente.visibility = View.GONE
            return
        }
        pag.estado.text = getString(R.string.pagina_estado, getString(R.string.pagina_de, p.page, p.numPages), total)
        pag.anterior.visibility = if (p.page > 1) View.VISIBLE else View.INVISIBLE
        pag.siguiente.visibility = if (p.page < p.numPages) View.VISIBLE else View.INVISIBLE
        pag.anterior.contentDescription = getString(R.string.desc_anterior, p.page - 1, p.numPages)
        pag.siguiente.contentDescription = getString(R.string.desc_siguiente, p.page + 1, p.numPages)
    }

    private fun mostrarError(texto: String) {
        adaptador.mostrar(emptyList())
        vista.pagArriba.root.visibility = View.GONE
        vista.pagAbajo.root.visibility = View.GONE
        vista.mensaje.text = texto
        vista.mensaje.visibility = View.VISIBLE
        vista.reintentar.visibility = View.VISIBLE
    }

    private fun ocupado(si: Boolean) {
        vista.progreso.visibility = if (si) View.VISIBLE else View.INVISIBLE
        vista.buscar.isEnabled = !si
        vista.limpiar.isEnabled = !si
        listOf(vista.pagArriba, vista.pagAbajo).forEach {
            it.anterior.isEnabled = !si
            it.siguiente.isEnabled = !si
        }
    }

    private fun abrirDetalle(id: Long) {
        startActivity(Intent(this, DetalleActivity::class.java).putExtra(DetalleActivity.EXTRA_ID, id))
    }

    private fun confirmarCierre() {
        MaterialAlertDialogBuilder(this)
            .setTitle(R.string.cerrar_sesion_pregunta)
            .setMessage(R.string.cerrar_sesion_detalle)
            .setNegativeButton(R.string.cancelar, null)
            .setPositiveButton(R.string.cerrar_sesion) { _, _ -> cerrarSesion() }
            .show()
    }

    /** POST /api/v1/auth/logout/ invalida el token en el servidor; luego se borra del teléfono. */
    private fun cerrarSesion() {
        ocupado(true)
        lifecycleScope.launch {
            ClienteApi.llamar { ClienteApi.servicio().logout() }
            almacen.borrar()
            irALogin(getString(R.string.sesion_cerrada), informativo = true)
        }
    }

    private companion object {
        const val ESTADO_PAGINA = "pagina"
        const val ESTADO_MERCADO = "mercado"
        const val ESTADO_ORIGEN = "origen"
    }
}
