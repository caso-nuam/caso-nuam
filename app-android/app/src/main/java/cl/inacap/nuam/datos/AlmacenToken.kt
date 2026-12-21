package cl.inacap.nuam.datos

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/**
 * Guarda el token de la API cifrado con una llave del Android Keystore.
 *
 * Usa solo las APIs estándar de la plataforma (KeyGenParameterSpec y Cipher
 * AES/GCM): la llave se genera dentro del Keystore y nunca sale de él. En las
 * preferencias queda solo el texto cifrado y el vector de inicialización.
 * Si la llave deja de servir (por ejemplo, tras restaurar el teléfono), el
 * token se descarta y se pide iniciar sesión otra vez.
 */
class AlmacenToken(context: Context) {

    private val prefs = context.applicationContext.getSharedPreferences(PREFERENCIAS, Context.MODE_PRIVATE)

    fun guardar(token: String, usuario: Usuario) {
        val cifrador = Cipher.getInstance(TRANSFORMACION).apply { init(Cipher.ENCRYPT_MODE, llave()) }
        val cifrado = cifrador.doFinal(token.toByteArray(Charsets.UTF_8))
        prefs.edit()
            .putString(CLAVE_TOKEN, Base64.encodeToString(cifrado, Base64.NO_WRAP))
            .putString(CLAVE_IV, Base64.encodeToString(cifrador.iv, Base64.NO_WRAP))
            .putString(CLAVE_USUARIO, usuario.username)
            .putString(CLAVE_CORREDOR, usuario.corredor?.nombre)
            .putString(CLAVE_ROLES, usuario.roles.joinToString(", "))
            .apply()
    }

    fun token(): String? {
        val cifrado = prefs.getString(CLAVE_TOKEN, null) ?: return null
        val iv = prefs.getString(CLAVE_IV, null) ?: return null
        return try {
            val cifrador = Cipher.getInstance(TRANSFORMACION).apply {
                init(Cipher.DECRYPT_MODE, llave(), GCMParameterSpec(BITS_ETIQUETA, Base64.decode(iv, Base64.NO_WRAP)))
            }
            String(cifrador.doFinal(Base64.decode(cifrado, Base64.NO_WRAP)), Charsets.UTF_8)
        } catch (e: Exception) {
            borrar()
            null
        }
    }

    fun corredor(): String? = prefs.getString(CLAVE_CORREDOR, null)

    fun roles(): String? = prefs.getString(CLAVE_ROLES, null)

    fun borrar() {
        prefs.edit().clear().apply()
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
        const val PREFERENCIAS = "nuam_sesion"
        const val CLAVE_TOKEN = "token_cifrado"
        const val CLAVE_IV = "token_iv"
        const val CLAVE_USUARIO = "usuario"
        const val CLAVE_CORREDOR = "corredor"
        const val CLAVE_ROLES = "roles"
    }
}
