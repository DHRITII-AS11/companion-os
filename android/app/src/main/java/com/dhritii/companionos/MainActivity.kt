package com.dhritii.companionos

import android.app.Activity
import android.os.Bundle
import android.graphics.Typeface
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import android.view.ViewGroup
import android.widget.*
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.nio.ByteBuffer
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class MainActivity : Activity() {
    private lateinit var api: EditText
    private lateinit var handle: EditText
    private lateinit var display: EditText
    private lateinit var master: EditText
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val root = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(28, 42, 28, 28) }
        root.addView(TextView(this).apply { text = "COMPANION OS"; textSize = 13f; letterSpacing = .18f })
        root.addView(TextView(this).apply { text = "Your companion, on Android."; textSize = 27f; typeface = Typeface.DEFAULT_BOLD; setPadding(0, 10, 0, 20) })
        api = field("API base URL (https://…)")
        handle = field("Principal handle")
        display = field("Display name")
        master = field("One-time master provisioning token").apply { inputType = 129 }
        listOf(api, handle, display, master).forEach { root.addView(it) }
        root.addView(Button(this).apply { text = "Provision / connect this device"; setOnClickListener { provision() } })
        root.addView(Button(this).apply { text = "Check authenticated session"; setOnClickListener { checkSession() } })
        root.addView(Button(this).apply { text = "Sign out and revoke sessions"; setOnClickListener { logout() } })
        status = TextView(this).apply { text = "The master token is used only for provisioning and is never stored."; textSize = 14f; setPadding(0, 24, 0, 0) }
        root.addView(status)
        setContentView(ScrollView(this).apply { addView(root) })
        api.setText(getPreferences(MODE_PRIVATE).getString("api", ""))
    }

    private fun field(label: String) = EditText(this).apply {
        hint = label; setSingleLine(true)
        layoutParams = LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT)
    }

    private fun provision() {
        val base = api.text.toString().trim().trimEnd('/')
        val h = handle.text.toString().trim()
        val d = display.text.toString().trim()
        val masterToken = master.text.toString()
        if (!base.startsWith("https://") || h.length < 3 || d.isBlank() || masterToken.isBlank()) {
            status.text = "Use an HTTPS API URL and provide a valid handle, display name and master token."; return
        }
        runRequest {
            val response = request("$base/api/v1/auth/principals", "POST",
                JSONObject().put("handle", h).put("display_name", d).toString(), "Bearer $masterToken")
            saveToken(response.getString("access_token"))
            getPreferences(MODE_PRIVATE).edit().putString("api", base).apply()
            runOnUiThread {
                master.text.clear()
                status.text = "Connected as ${response.optString("display_name")} (@${response.optString("handle")})."
            }
        }
    }

    private fun checkSession() {
        val token = loadToken() ?: run { status.text = "No saved session. Provision this device first."; return }
        val base = api.text.toString().trim().trimEnd('/')
        runRequest {
            val me = request("$base/api/v1/auth/me", "GET", null, "Bearer $token")
            runOnUiThread { status.text = "Authenticated: ${me.optString("display_name")} · @${me.optString("handle")}" }
        }
    }

    private fun logout() {
        val token = loadToken() ?: run { status.text = "No active session."; return }
        val base = api.text.toString().trim().trimEnd('/')
        runRequest {
            request("$base/api/v1/auth/logout", "POST", "{}", "Bearer $token")
            clearToken()
            runOnUiThread { status.text = "Server session revoked and local token removed." }
        }
    }

    private fun runRequest(block: () -> Unit) {
        status.text = "Connecting…"
        Thread { try { block() } catch (e: Exception) {
            runOnUiThread { status.text = "Request failed: ${e.message ?: "network error"}" }
        } }.start()
    }

    private fun request(url: String, method: String, body: String?, bearer: String): JSONObject {
        val c = URL(url).openConnection() as HttpURLConnection
        c.requestMethod = method; c.connectTimeout = 12_000; c.readTimeout = 15_000
        c.setRequestProperty("Authorization", bearer); c.setRequestProperty("Accept", "application/json")
        if (body != null) {
            c.doOutput = true; c.setRequestProperty("Content-Type", "application/json")
            c.outputStream.use { it.write(body.toByteArray(Charsets.UTF_8)) }
        }
        val code = c.responseCode
        val stream = if (code in 200..299) c.inputStream else c.errorStream
        val text = stream?.bufferedReader()?.use { it.readText() } ?: "{}"
        c.disconnect()
        if (code !in 200..299) throw IllegalStateException("HTTP $code: ${runCatching { JSONObject(text).optString("detail") }.getOrDefault(text)}")
        return JSONObject(text)
    }

    private fun key(): SecretKey {
        val store = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        (store.getKey(KEY_ALIAS, null) as? SecretKey)?.let { return it }
        val gen = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        gen.init(KeyGenParameterSpec.Builder(KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM).setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setRandomizedEncryptionRequired(true).build())
        return gen.generateKey()
    }

    private fun saveToken(token: String) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key())
        val encrypted = cipher.doFinal(token.toByteArray(Charsets.UTF_8))
        val payload = ByteBuffer.allocate(4 + cipher.iv.size + encrypted.size).putInt(cipher.iv.size).put(cipher.iv).put(encrypted).array()
        getPreferences(MODE_PRIVATE).edit().putString("principal_token", Base64.encodeToString(payload, Base64.NO_WRAP)).apply()
    }

    private fun loadToken(): String? = runCatching {
        val encoded = getPreferences(MODE_PRIVATE).getString("principal_token", null) ?: return null
        val bytes = ByteBuffer.wrap(Base64.decode(encoded, Base64.NO_WRAP))
        val iv = ByteArray(bytes.int).also { bytes.get(it) }
        val encrypted = ByteArray(bytes.remaining()).also { bytes.get(it) }
        Cipher.getInstance("AES/GCM/NoPadding").run {
            init(Cipher.DECRYPT_MODE, key(), GCMParameterSpec(128, iv))
            String(doFinal(encrypted), Charsets.UTF_8)
        }
    }.getOrNull()

    private fun clearToken() { getPreferences(MODE_PRIVATE).edit().remove("principal_token").apply() }

    companion object { private const val KEY_ALIAS = "companion-os-principal-token-v1" }
}
