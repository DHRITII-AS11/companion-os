package com.dhritii.companion

import android.os.Bundle
import android.os.Build
import android.view.View
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import androidx.fragment.app.FragmentActivity
import androidx.biometric.BiometricPrompt
import androidx.core.content.ContextCompat
import com.journeyapps.barcodescanner.ScanContract
import com.journeyapps.barcodescanner.ScanOptions
import org.json.JSONObject
import org.json.JSONArray
import java.net.HttpURLConnection
import java.net.URL
import java.nio.charset.StandardCharsets
import java.util.UUID
import java.util.concurrent.Executors
import android.util.Base64

/**
 * Companion trusted-device client.
 *
 * The account password is exchanged only with the configured HTTPS Companion API.
 * The device private key never leaves Android Keystore; every pairing/recovery
 * signature is gated by a per-operation strong-biometric CryptoObject prompt.
 */
class MainActivity : FragmentActivity() {
    private val keyStore by lazy { TrustedDeviceKeyStore() }
    private val executor = Executors.newSingleThreadExecutor()
    private lateinit var apiInput: EditText
    private lateinit var companionIdInput: EditText
    private lateinit var passwordInput: EditText
    private lateinit var pairingInput: EditText
    private lateinit var status: TextView
    private lateinit var pendingContainer: LinearLayout
    private var accessToken: String? = null
    private var apiOrigin: String = ""
    private lateinit var deviceId: String

    private val qrScanner = registerForActivityResult(ScanContract()) { result ->
        if (!result.contents.isNullOrBlank()) {
            pairingInput.setText(result.contents)
            showStatus("Pairing payload scanned. Sign in, then confirm pairing.")
        } else showStatus("Pairing scan cancelled.")
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val prefs = getSharedPreferences("companion_trusted_device", MODE_PRIVATE)
        apiOrigin = prefs.getString("api_base", "") ?: ""
        deviceId = prefs.getString("device_id", null) ?: UUID.randomUUID().toString().also {
            prefs.edit().putString("device_id", it).apply()
        }

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(40, 44, 40, 40)
        }
        fun label(text: String) = TextView(this).apply { this.text = text; textSize = 14f }
        apiInput = EditText(this).apply {
            hint = "https://your-companion-api.example.com"
            setSingleLine(true)
            setText(prefs.getString("api_base", ""))
        }
        companionIdInput = EditText(this).apply { hint = "Companion ID (COS-…)"; setSingleLine(true) }
        passwordInput = EditText(this).apply {
            hint = "Account password"
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
            setSingleLine(true)
        }
        pairingInput = EditText(this).apply {
            hint = "Paste pairing payload JSON or scan its QR"
            minLines = 3
            gravity = android.view.Gravity.TOP
        }
        status = label("Sign in to pair this device or approve a recovery request.")
        pendingContainer = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }

        root.addView(label("Companion OS · Trusted device"))
        root.addView(label("API origin (HTTPS only)"))
        root.addView(apiInput)
        root.addView(label("Companion ID"))
        root.addView(companionIdInput)
        root.addView(label("Password"))
        root.addView(passwordInput)
        root.addView(Button(this).apply {
            text = "Sign in"
            setOnClickListener { signIn() }
        })
        root.addView(label("Pair this Android device"))
        root.addView(pairingInput)
        root.addView(Button(this).apply {
            text = "Scan pairing QR"
            setOnClickListener {
                qrScanner.launch(ScanOptions().apply {
                    setDesiredBarcodeFormats(ScanOptions.QR_CODE)
                    setPrompt("Scan the short-lived Companion OS pairing QR")
                    setBeepEnabled(false)
                    setOrientationLocked(true)
                })
            }
        })
        root.addView(Button(this).apply {
            text = "Approve pairing with biometrics"
            setOnClickListener { pairDevice() }
        })
        root.addView(Button(this).apply {
            text = "Check recovery requests"
            setOnClickListener { refreshRecoveryRequests() }
        })
        root.addView(label("Pending recovery approvals"))
        root.addView(pendingContainer)
        root.addView(status)

        val scroll = ScrollView(this).apply { addView(root) }
        setContentView(scroll)
    }

    private fun validateApiBase(): Boolean {
        return try {
            val value = apiInput.text.toString().trim().trimEnd('/')
            val parsed = URL(value)
            require(parsed.protocol.equals("https", ignoreCase = true) && parsed.host.isNotBlank() &&
                (parsed.path.isNullOrEmpty() || parsed.path == "/") && parsed.userInfo == null &&
                parsed.query == null && parsed.ref == null) {
                "Configure a valid HTTPS API origin without credentials, path, query or fragment."
            }
            apiOrigin = value
            getSharedPreferences("companion_trusted_device", MODE_PRIVATE)
                .edit().putString("api_base", value).apply()
            true
        } catch (failure: Exception) {
            showStatus(failure.message ?: "Configure a valid HTTPS API origin.")
            false
        }
    }

    private fun apiBase(): String {
        check(apiOrigin.isNotBlank()) { "Configure the HTTPS API origin first." }
        return apiOrigin
    }

    /** Small JSON transport with bounded timeouts; always called on executor thread. */
    private fun request(path: String, method: String, body: JSONObject? = null): JSONObject {
        val connection = (URL(apiBase() + path).openConnection() as HttpURLConnection).apply {
            requestMethod = method
            instanceFollowRedirects = false
            connectTimeout = 10_000
            readTimeout = 15_000
            setRequestProperty("Accept", "application/json")
            accessToken?.let { setRequestProperty("Authorization", "Bearer $it") }
            if (body != null) {
                doOutput = true
                setRequestProperty("Content-Type", "application/json")
            }
        }
        try {
            if (body != null) connection.outputStream.use {
                it.write(body.toString().toByteArray(StandardCharsets.UTF_8))
            }
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val text = stream?.bufferedReader(StandardCharsets.UTF_8)?.use { it.readText() }.orEmpty()
            val result = if (text.isBlank()) JSONObject() else JSONObject(text)
            if (code !in 200..299) {
                throw IllegalStateException(result.optString("detail", "Companion API request failed ($code)"))
            }
            return result
        } finally {
            connection.disconnect()
        }
    }

    private fun onWorker(task: () -> String) {
        showStatus("Working securely…")
        executor.execute {
            try {
                val message = task()
                runOnUiThread { showStatus(message) }
            } catch (failure: Exception) {
                runOnUiThread { showStatus(failure.message ?: "Request failed.") }
            }
        }
    }

    private fun signIn() {
        if (!validateApiBase()) return
        val companionId = companionIdInput.text.toString().trim()
        val password = passwordInput.text.toString()
        if (companionId.isBlank() || password.isBlank()) {
            showStatus("Enter your Companion ID and password.")
            return
        }
        onWorker {
            val response = request("/api/v1/identity/login", "POST", JSONObject()
                .put("companion_id", companionId).put("password", password))
            accessToken = response.getString("access_token")
            runOnUiThread { passwordInput.text.clear() }
            "Signed in as ${response.optString("companion_id", companionId)}. The session token stays in memory."
        }
    }

    private fun pairDevice() {
        if (!validateApiBase()) return
        if (accessToken.isNullOrBlank()) {
            showStatus("Sign in before pairing.")
            return
        }
        val payload = try { JSONObject(pairingInput.text.toString()) }
        catch (_: Exception) { showStatus("Pairing payload must be valid JSON. Generate it from Companion Security in the browser."); return }
        val pairingToken = payload.optString("pairing_token")
        val challengeId = payload.optString("challenge_id")
        val ownerId = payload.optString("owner_id")
        if (pairingToken.isBlank() || challengeId.isBlank() || ownerId.isBlank()) {
            showStatus("Pairing payload is missing pairing_token, challenge_id or owner_id.")
            return
        }
        val deviceName = payload.optString("device_name", Build.MODEL ?: "Android device")
        try {
            val publicKey = keyStore.createOrGetPublicKey()
            val signedPayload = "companion-os-pair-v1|$challengeId|$ownerId|$deviceId"
                .toByteArray(StandardCharsets.UTF_8)
            val signature = keyStore.prepareSignature(signedPayload)
            authenticate("Approve device pairing", signature) { proof ->
                onWorker {
                    request("/api/v1/identity/pairing/complete", "POST", JSONObject()
                        .put("pairing_token", pairingToken)
                        .put("device_id", deviceId)
                        .put("device_name", deviceName)
                        .put("public_key", publicKey)
                        .put("proof", Base64.encodeToString(proof, Base64.NO_WRAP)))
                    runOnUiThread { pairingInput.text.clear() }
                    "This Android device is now registered as trusted. Keep the app installed to approve recovery."
                }
            }
        } catch (failure: Exception) {
            showStatus(failure.message ?: "Could not prepare secure device pairing.")
        }
    }

    private fun refreshRecoveryRequests() {
        if (!validateApiBase()) return
        if (accessToken.isNullOrBlank()) {
            showStatus("Sign in before checking recovery requests.")
            return
        }
        onWorker {
            val result = request("/api/v1/identity/recovery/pending", "GET")
            val challenges = result.optJSONArray("challenges") ?: JSONArray()
            runOnUiThread {
                pendingContainer.removeAllViews()
                if (challenges.length() == 0) {
                    pendingContainer.addView(TextView(this).apply { text = "No pending recovery requests." })
                } else {
                    for (index in 0 until challenges.length()) {
                        val challenge = challenges.getJSONObject(index)
                        val id = challenge.getString("challenge_id")
                        val payload = challenge.getString("signature_payload")
                        pendingContainer.addView(Button(this).apply {
                            text = "Approve recovery · ${id.take(12)}…"
                            setOnClickListener { approveRecovery(id, payload) }
                        })
                    }
                }
            }
            "${challenges.length()} pending recovery request(s) found."
        }
    }

    private fun approveRecovery(challengeId: String, signaturePayload: String) {
        if (accessToken.isNullOrBlank()) return showStatus("Sign in before approving recovery.")
        try {
            val signature = keyStore.prepareSignature(signaturePayload.toByteArray(StandardCharsets.UTF_8))
            authenticate("Approve password recovery", signature) { proof ->
                onWorker {
                    request("/api/v1/identity/recovery/approve", "POST", JSONObject()
                        .put("challenge_id", challengeId)
                        .put("device_id", deviceId)
                        .put("signature", Base64.encodeToString(proof, Base64.NO_WRAP)))
                    "Recovery approved. The requesting browser can now retrieve its encrypted, one-time reset authorization."
                }
            }
        } catch (failure: Exception) {
            showStatus(failure.message ?: "Could not prepare recovery approval.")
        }
    }

    private fun authenticate(title: String, signature: java.security.Signature, onSigned: (ByteArray) -> Unit) {
        val authenticators = androidx.biometric.BiometricManager.Authenticators.BIOMETRIC_STRONG
        val availability = androidx.biometric.BiometricManager.from(this).canAuthenticate(authenticators)
        if (availability != androidx.biometric.BiometricManager.BIOMETRIC_SUCCESS) {
            showStatus(when (availability) {
                androidx.biometric.BiometricManager.BIOMETRIC_ERROR_NONE_ENROLLED ->
                    "Enroll a strong biometric in Android settings before pairing or approving recovery."
                androidx.biometric.BiometricManager.BIOMETRIC_ERROR_NO_HARDWARE ->
                    "This device has no supported strong biometric hardware."
                androidx.biometric.BiometricManager.BIOMETRIC_ERROR_HW_UNAVAILABLE ->
                    "Biometric hardware is temporarily unavailable. Try again."
                else -> "Strong biometric authentication is unavailable on this device."
            })
            return
        }
        val prompt = BiometricPrompt(
            this,
            ContextCompat.getMainExecutor(this),
            object : BiometricPrompt.AuthenticationCallback() {
                override fun onAuthenticationSucceeded(result: BiometricPrompt.AuthenticationResult) {
                    try {
                        val operation = result.cryptoObject?.signature ?: error("Signature operation unavailable")
                        onSigned(operation.sign())
                    } catch (failure: Exception) {
                        showStatus(failure.message ?: "Signing failed.")
                    }
                }
                override fun onAuthenticationError(errorCode: Int, errString: CharSequence) {
                    showStatus("Authentication cancelled: $errString")
                }
                override fun onAuthenticationFailed() {
                    showStatus("Authentication was not recognized. Try again.")
                }
            }
        )
        val info = BiometricPrompt.PromptInfo.Builder()
            .setTitle(title)
            .setSubtitle("Confirm with a strong biometric. Your private key never leaves this device.")
            .setAllowedAuthenticators(authenticators)
            .build()
        prompt.authenticate(info, BiometricPrompt.CryptoObject(signature))
    }

    private fun showStatus(message: String) {
        if (::status.isInitialized) runOnUiThread { status.text = message }
    }

    override fun onDestroy() {
        executor.shutdownNow()
        super.onDestroy()
    }
}
