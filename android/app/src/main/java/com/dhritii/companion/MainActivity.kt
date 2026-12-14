package com.dhritii.companion

import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import androidx.fragment.app.FragmentActivity
import androidx.biometric.BiometricPrompt
import androidx.core.content.ContextCompat
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import java.nio.charset.StandardCharsets

class MainActivity : FragmentActivity() {
    private val keyStore by lazy { TrustedDeviceKeyStore() }
    private lateinit var status: TextView
    private val qrScanner = registerForActivityResult(ScanContract()) { result ->
        status.text = if (result.contents.isNullOrBlank()) {
            "Pairing scan cancelled."
        } else {
            // Keep challenge opaque and in memory only; do not persist QR contents.
            "Pairing challenge scanned. Server-side pairing is not connected yet."
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(48, 64, 48, 48)
        }
        status = TextView(this).apply {
            text = "Trusted-device companion\nNative Android Keystore + biometric signing"
            textSize = 18f
        }
        layout.addView(status)
        layout.addView(Button(this).apply {
            text = "Scan pairing QR"
            setOnClickListener {
                qrScanner.launch(ScanOptions().apply {
                    setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                    setPrompt("Scan the pairing QR shown by Companion OS")
                    setBeepEnabled(false)
                    setOrientationLocked(true)
                })
            }
        })
        layout.addView(Button(this).apply {
            text = "Create device key"
            setOnClickListener {
                try {
                    val publicKey = keyStore.createOrGetPublicKey()
                    status.text = "Device key ready. Public key (Base64 DER):\n$publicKey\nPrivate key remains in Android Keystore."
                } catch (failure: Exception) {
                    status.text = "Could not create device key: ${failure.message}"
                }
            }
        })
        layout.addView(Button(this).apply {
            text = "Test biometric-gated signing"
            setOnClickListener { authenticateAndSign() }
        })
        layout.addView(Button(this).apply {
            text = "Remove local device key"
            setOnClickListener {
                keyStore.deleteKey()
                status.text = "Local key removed. Server-side revocation is a separate operation."
            }
        })
        setContentView(layout)
    }

    private fun authenticateAndSign() {
        try {
            val signature = keyStore.prepareSignature(
                "companion-os-device-key-self-test-v1".toByteArray(StandardCharsets.UTF_8)
            )
            val prompt = BiometricPrompt(
                this,
                ContextCompat.getMainExecutor(this),
                object : BiometricPrompt.AuthenticationCallback() {
                    override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                        try {
                            val operation = result.cryptoObject?.signature ?: error("Signature operation unavailable")
                            val proof = operation.sign()
                            status.text = "Local authentication succeeded. Proof generated (${proof.size} bytes); not transmitted."
                        } catch (failure: Exception) {
                            status.text = "Signing failed: ${failure.message}"
                        }
                    }
                }
            )
            val promptInfo = BiometricPrompt.PromptInfo.Builder()
                .setTitle("Approve trusted-device operation")
                .setSubtitle("Authenticate locally to use this device's private key")
                .setAllowedAuthenticators(
                    androidx.biometric.BiometricManager.Authenticators.BIOMETRIC_STRONG or
                        androidx.biometric.BiometricManager.Authenticators.DEVICE_CREDENTIAL
                )
                .build()
            prompt.authenticate(promptInfo, BiometricPrompt.CryptoObject(signature))
        } catch (failure: Exception) {
            status.text = "Unable to start secure signing: ${failure.message}"
        }
    }
}
