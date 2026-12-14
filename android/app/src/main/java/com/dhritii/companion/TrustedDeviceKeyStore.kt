package com.dhritii.companion

import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.security.keystore.KeyInfo
import android.util.Base64
import java.security.KeyFactory
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.Signature
import java.security.spec.ECGenParameterSpec

/** Non-exportable P-256 signing key protected by Android Keystore authentication. */
class TrustedDeviceKeyStore(private val alias: String = DEFAULT_ALIAS) {
    fun createOrGetPublicKey(): String {
        val store = keyStore()
        if (!store.containsAlias(alias)) {
            val generator = KeyPairGenerator.getInstance(KeyProperties.KEY_ALGORITHM_EC, ANDROID_KEY_STORE)
            val spec = KeyGenParameterSpec.Builder(alias, KeyProperties.PURPOSE_SIGN or KeyProperties.PURPOSE_VERIFY)
                .setAlgorithmParameterSpec(ECGenParameterSpec("secp256r1"))
                .setDigests(KeyProperties.DIGEST_SHA256)
                .setUserAuthenticationRequired(true)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                // A per-operation CryptoObject signature requires BIOMETRIC_STRONG.
                // DEVICE_CREDENTIAL cannot be combined with a CryptoObject prompt.
                spec.setUserAuthenticationParameters(0, KeyProperties.AUTH_BIOMETRIC_STRONG)
            } else {
                // API 28–29 support the validity-window API but not the newer auth-type API.
                @Suppress("DEPRECATION")
                spec.setUserAuthenticationValidityDurationSeconds(0)
            }
            generator.initialize(spec.build())
            generator.generateKeyPair()
        }
        val certificate = store.getCertificate(alias) ?: error("Device key certificate unavailable")
        val privateKey = store.getKey(alias, null) as? java.security.PrivateKey
            ?: error("Device private key unavailable")
        val keyInfo = KeyFactory.getInstance(privateKey.algorithm, ANDROID_KEY_STORE)
            .getKeySpec(privateKey, KeyInfo::class.java)
        if (!keyInfo.isInsideSecureHardware) {
            store.deleteEntry(alias)
            error("This device cannot protect trusted-device keys in secure hardware. Pairing is disabled.")
        }
        return Base64.encodeToString(certificate.publicKey.encoded, Base64.NO_WRAP)
    }

    fun prepareSignature(payload: ByteArray): Signature {
        val privateKey = keyStore().getKey(alias, null) as? java.security.PrivateKey
            ?: error("No trusted-device key exists on this device")
        return Signature.getInstance("SHA256withECDSA").apply {
            initSign(privateKey)
            update(payload)
        }
    }

    fun deleteKey() { keyStore().deleteEntry(alias) }

    private fun keyStore(): KeyStore = KeyStore.getInstance(ANDROID_KEY_STORE).apply { load(null) }

    companion object {
        private const val ANDROID_KEY_STORE = "AndroidKeyStore"
        private const val DEFAULT_ALIAS = "dhritii.trusted-device.p256.v2"
    }
}
