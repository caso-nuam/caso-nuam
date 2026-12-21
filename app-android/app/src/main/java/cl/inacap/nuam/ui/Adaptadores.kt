package cl.inacap.nuam.ui

import android.annotation.SuppressLint
import android.view.LayoutInflater
import android.view.ViewGroup
import android.widget.TextView
import androidx.core.content.ContextCompat
import androidx.recyclerview.widget.RecyclerView
import cl.inacap.nuam.R
import cl.inacap.nuam.databinding.ItemCalificacionBinding
import cl.inacap.nuam.databinding.ItemFactorBinding
import cl.inacap.nuam.datos.CalificacionResumen
import cl.inacap.nuam.datos.FactorDetalle
import cl.inacap.nuam.util.Formato

/** Etiqueta Oficial / Local con los colores de la web (.etiqueta.oficial y .etiqueta.local). */
fun pintarEtiqueta(etiqueta: TextView, origen: String, textoLocal: Int, textoOficial: Int) {
    val local = origen == "LOCAL"
    etiqueta.setText(if (local) textoLocal else textoOficial)
    etiqueta.setBackgroundResource(if (local) R.drawable.fondo_etiqueta_local else R.drawable.fondo_etiqueta_oficial)
    etiqueta.setTextColor(ContextCompat.getColor(etiqueta.context, if (local) R.color.exito else R.color.primario_texto))
}

class AdaptadorCalificaciones(private val alElegir: (Long) -> Unit) :
    RecyclerView.Adapter<AdaptadorCalificaciones.Fila>() {

    private var datos: List<CalificacionResumen> = emptyList()

    @SuppressLint("NotifyDataSetChanged")
    fun mostrar(nuevos: List<CalificacionResumen>) {
        datos = nuevos
        notifyDataSetChanged()
    }

    class Fila(val vista: ItemCalificacionBinding) : RecyclerView.ViewHolder(vista.root)

    override fun onCreateViewHolder(padre: ViewGroup, tipo: Int) =
        Fila(ItemCalificacionBinding.inflate(LayoutInflater.from(padre.context), padre, false))

    override fun getItemCount() = datos.size

    override fun onBindViewHolder(fila: Fila, posicion: Int) {
        val c = datos[posicion]
        val ctx = fila.vista.root.context
        val fecha = Formato.fecha(c.fechaPago)
        val suma = Formato.factor(c.suma8a19)
        fila.vista.instrumento.text = c.instrumento
        pintarEtiqueta(fila.vista.etiqueta, c.origen, R.string.etiqueta_local, R.string.etiqueta_oficial)
        fila.vista.datos.text = ctx.getString(R.string.item_datos, c.ejercicio, c.mercadoNombre, fecha)
        fila.vista.secuencia.text = ctx.getString(R.string.item_secuencia, c.secuencia, c.numeroDividendo)
        fila.vista.suma.text = ctx.getString(R.string.item_suma, suma)
        fila.vista.tarjeta.contentDescription = ctx.getString(
            R.string.item_desc,
            c.instrumento,
            ctx.getString(if (c.origen == "LOCAL") R.string.etiqueta_local else R.string.etiqueta_oficial),
            c.ejercicio,
            c.mercadoNombre,
            fecha,
            c.secuencia,
            suma,
        )
        fila.vista.tarjeta.setOnClickListener { alElegir(c.id) }
    }
}

class AdaptadorFactores(private val datos: List<FactorDetalle>) : RecyclerView.Adapter<AdaptadorFactores.Celda>() {

    class Celda(val vista: ItemFactorBinding) : RecyclerView.ViewHolder(vista.root)

    override fun onCreateViewHolder(padre: ViewGroup, tipo: Int) =
        Celda(ItemFactorBinding.inflate(LayoutInflater.from(padre.context), padre, false))

    override fun getItemCount() = datos.size

    override fun onBindViewHolder(celda: Celda, posicion: Int) {
        val f = datos[posicion]
        val ctx = celda.vista.root.context
        // Como la web: el monto solo aparece si la columna lo tiene.
        val rotulo = if (f.monto != null) {
            ctx.getString(R.string.factor_col_monto, f.columna, Formato.monto(f.monto))
        } else {
            ctx.getString(R.string.factor_col, f.columna)
        }
        val valor = Formato.factor(f.factor)
        celda.vista.rotulo.text = rotulo
        celda.vista.valor.text = valor
        celda.vista.root.contentDescription = "$rotulo: $valor"
    }
}
