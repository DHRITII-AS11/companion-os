# Companion OS Android client

Native Android trusted-device companion for Companion OS. It connects to the versioned identity API over HTTPS and uses Android Keystore for non-exportable P-256 signing keys.

## Requirements

- Android Studio with Android SDK Platform 35
- JDK 17
- Gradle 8.9 / Android Gradle Plugin 8.7.x
- Android 9 (API 28) or newer
- A reachable Companion OS API origin with HTTPS

## Build

Open this `android/` directory in Android Studio, or run:

```bash
gradle -p android assembleDebug --max-workers=2
```

## Account sign-in

1. Enter the HTTPS API origin (for example, your deployed API origin).
2. Sign in using the Companion ID and password created by the web account flow.
3. The access token is kept in memory only; it is not written to local storage. The password field is cleared after successful sign-in.
4. The API origin is saved in app preferences. Clear app data to remove it.

## Pair this device

1. In the web app, open **Security → Generate pairing payload**.
2. Copy the short-lived JSON payload (valid for three minutes).
3. Paste it into the Android app's pairing field. The scanner can also consume a QR containing the same JSON.
4. Select **Approve pairing with biometrics** and complete the system prompt.
5. The app sends the public key and a signature over the server challenge. The backend marks the device trusted only after proof verification.

The pairing payload is a one-time bearer secret. Do not post it, send it to third parties, or leave it visible after use.

## Approve password recovery

1. Sign in on the Android app with the same Companion ID.
2. Select **Check recovery requests**.
3. Choose the pending request and approve it using the system biometric/device credential prompt.
4. The app signs the server-provided challenge with the Android Keystore key and sends only the signature.
5. The backend encrypts the reset authorization for the requesting browser. The Android app never receives the raw reset token.

## Security properties

- P-256 private key is generated and retained in hardware-backed Android Keystore; software-backed keys are rejected and the private key is never exported.
- Pairing and recovery signatures require per-operation strong biometric authentication through a CryptoObject.
- API traffic requires HTTPS; redirects are not followed, preventing downgrade to cleartext HTTP.
- Passwords are not persisted by the app; bearer access tokens remain in process memory.
- Device ID is persisted locally so it remains stable across app restarts.
- Android 9–10 use the compatible biometric-only CryptoObject prompt; Android 9+ requires an enrolled strong biometric for each signing operation; device-credential fallback is intentionally disabled because CryptoObject-backed signing cannot safely use that fallback.

## Remaining device acceptance

GitHub Actions can compile the debug APK but cannot prove secure-hardware backing, biometric enrollment behavior, network reachability on a physical device, or OEM-specific lifecycle behavior. Complete a physical-device QA pass before marking the parent authentication workstream production-ready.
