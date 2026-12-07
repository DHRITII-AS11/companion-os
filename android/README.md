# Companion OS Android client

A native Android application module, independent of the React web frontend.

## Requirements
- Android Studio with Android SDK Platform 35
- JDK 17
- Gradle 8.9 / Android Gradle Plugin 8.7.x

## Build
Open this `android/` directory in Android Studio, or run `gradle :app:assembleDebug` from it.

## Implemented native foundations
- P-256 ECDSA key generation in Android Keystore.
- Non-exportable private key requiring strong biometric or device-credential authentication for signing.
- Native QR scanning using ZXing Android Embedded.
- Local signing self-test; no biometric data or private key is transmitted.

## Integration status
This first native-client foundation does not yet register the public key with the backend or submit signed recovery challenges. Those flows must be connected to the backend's versioned pairing/recovery API. The UI does not claim the device is trusted until the server confirms registration.
