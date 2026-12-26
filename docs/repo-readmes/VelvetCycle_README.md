# VelvetCycle

Privacy-first native Android period and cycle tracker built in Kotlin for users in India. Designed to work offline-first with encrypted on-device storage, discreet calculator-disguise access, and regional language support (Hindi and Telugu).

> **Placement Note:** Copy this file into `N-AVTEJ/VelvetCycle_tracker_app/README.md` (currently missing a README) and update any package/build specifics if they differ in your local Android Studio project.

---

## Core Capabilities

- **Discreet Access Lock**: Calculator-disguise entry screen backed by PIN and Android Biometric authentication.
- **Local-First Privacy**: Cycle logs, symptoms, and notes remain on-device in encrypted local storage with no cloud account requirement and no ad trackers.
- **Regional Localization**: Interface and health guidance localized for English, Hindi, and Telugu.
- **Cycle Prediction & Reminders**: Local cycle-length estimation with configurable notification reminders.

---

## Architecture

```
+-------------------------------------------------------------+
|                   Android UI Layer (Kotlin)                 |
|  [Calculator Disguise] -> [Biometric / PIN Gate] -> [Home]  |
+------------------------------+------------------------------+
                               |
                               v
+-------------------------------------------------------------+
|                     Domain & ViewModels                     |
|   CyclePredictionEngine   |   ReminderScheduler   |  i18n   |
+------------------------------+------------------------------+
                               |
                               v
+-------------------------------------------------------------+
|                   Encrypted Local Storage                   |
|        Room / EncryptedSharedPreferences (On-Device)        |
+-------------------------------------------------------------+
```

---

## Tech Stack

- **Language**: Kotlin
- **Platform**: Android SDK (Native)
- **Security**: BiometricPrompt, Encrypted local storage, Calculator disguise lock
- **Localization**: Android String Resources (`en`, `hi`, `te`)

---

## Local Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/N-AVTEJ/VelvetCycle_tracker_app.git
   ```
2. Open the project in **Android Studio** (Hedgehog or newer).
3. Sync Gradle dependencies and run on an Android emulator or physical device (API 26+).

---

## License

MIT License — see `LICENSE` for details.
