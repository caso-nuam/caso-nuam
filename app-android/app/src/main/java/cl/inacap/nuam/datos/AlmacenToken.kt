package cl.inacap.nuam.datos

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import androidx.datastore.core.DataStore
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import kotlinx.coroutines.flow.first
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

private val Context.almacenSesion: DataStore<Preferences> by preferencesDataStore(name = "nuam_sesion")

/** Sesión guardada en el teléfono. El token solo existe descifrado en memoria. */
data class SesionGuardada(val token: String, val usuario: String, val corredor: String?, val roles: String)

/**
 * Guarda el token de la API cifrado con una llave del Android Keystore, en DataStore.
 *
 * Usa solo las APIs estándar de la plataforma (KeyGenParameterSpec y Cipher
 * AES/GCM): la llave se genera dentro del Keystore y nunca sale de él. En DataStore
 * queda solo el texto cifrado, el vector de inicialización y datos de la cabecera
 * (usuario, corredor, roles). Si la llave deja de servir (por ejemplo, tras restaurar
 * el teléfono), el token se descarta y se pide iniciar sesión otra vez.
 */
class AlmacenToken(context: Context) {

    private val datos = context.applicationContext.almacenSesion

    suspend fun guardar(token: String, usuario: Usuario) {
        val cifrador = Cipher.getInstance(TRANSFORMACION).apply { init(Cipher.ENCRYPT_MODE, llave()) }
        val cifrado = cifrador.doFinal(token.toByteArray(Charsets.UTF_8))
        val roles = usuario.roles.joinToString(", ")
        datos.edit {
            it[CLAVE_TOKEN] = Base64.encodeToString(cifrado, Base64.NO_WRAP)
            it[CLAVE_IV] = Base64.encodeToString(cifrador.iv, Base64.NO_WRAP)
            it[CLAVE_USUARIO] = usuario.username
            it[CLAVE_ROLES] = roles
            val corredor = usuario.corredor?.nombre
            if (corredor != null) it[CLAVE_CORREDOR] = corredor else it.remove(CLAVE_CORREDOR)
        }
        SesionActual.fijar(SesionGuardada(token, usuario.username, usuario.corredor?.nombre, roles))
    }

    /** Lee la sesión guardada; si no hay o no se puede descifrar, devuelve null y limpia. */
    suspend fun leer(): SesionGuardada? {
        val p = datos.data.first()
        val cifrado = p[CLAVE_TOKEN] ?: return null
        val iv = p[CLAVE_IV] ?: return null
        return try {
            val cifrador = Cipher.getInstance(TRANSFORMACION).apply {
                init(Cipher.DECRYPT_MODE, llave(), GCMParameterSpec(BITS_ETIQUETA, Base64.decode(iv, Base64.NO_WRAP)))
            }
            val token = String(cifrador.doFinal(Base64.decode(cifrado, Base64.NO_WRAP)), Charsets.UTF_8)
            SesionGuardada(token, p[CLAVE_USUARIO].orEmpty(), p[CLAVE_CORREDOR], p[CLAVE_ROLES].orEmpty())
                .also { SesionActual.fijar(it) }
        } catch (e: Exception) {
            borrar()
            null
        }
    }

    suspend fun borrar() {
        SesionActual.fijar(null)
        datos.edit { it.clear() }
    }

    private fun llave(): SecretKey {
        val almacen = KeyStore.getInstance(PROVEEDOR).apply { load(null) }
        (almacen.getKey(ALIAS, null) as SecretKey?)?.let { return it }
        val generador = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, PROVEEDOR)
        generador.init(
            KeyGenParameterSpec.Builder(ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
                .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
                .setKeySize(256)
                .build(),
        )
        return generador.generateKey()
    }

    private companion object {
        const val PROVEEDOR = "AndroidKeyStore"
        const val ALIAS = "nuam_token_api"
        const val TRANSFORMACION = "AES/GCM/NoPadding"
        const val BITS_ETIQUETA = 128
        val CLAVE_TOKEN = stringPreferencesKey("token_cifrado")
        val CLAVE_IV = stringPreferencesKey("token_iv")
        val CLAVE_USUARIO = stringPreferencesKey("usuario")
        val CLAVE_CORREDOR = stringPreferencesKey("corredor")
        val CLAVE_ROLES = stringPreferencesKey("roles")
    }
}

/** Sesión en memoria del proceso: la usa el interceptor HTTP, que no puede suspender. */
object SesionActual {
    @Volatile
    var sesion: SesionGuardada? = null
        private set

    fun fijar(nueva: SesionGuardada?) {
        sesion = nueva
    }
}
