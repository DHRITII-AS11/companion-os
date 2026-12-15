# Companion OS Android client — acceptance foundation

Native Kotlin client foundation for the existing principal-token API.

Implemented:
- HTTPS-only API configuration.
- Master-token principal provisioning; master credential is memory-only and cleared after use.
- AES-GCM principal-token encryption using Android Keystore.
- Authenticated identity check (`GET /api/v1/auth/me`).
- Server-side token revocation (`POST /api/v1/auth/logout`) and local token deletion.
- Bounded network timeouts and visible API errors.

Build with Android Studio, JDK 17, AGP 8.7.3, Kotlin 2.0.21 and Android SDK 35.

This is not yet accepted as a release-ready Android application. Required: Gradle/SDK build, emulator and physical-device tests, API integration tests with a non-production principal, accessibility review, lifecycle/network-loss tests and signed APK/AAB validation. Never use a production master token for testing.
