# B04 Firebase Cloud Messaging (FCM HTTP v1) Setup Guide

**Status:** Code is **already implemented and privacy-safe** on both Android and backend. Only Firebase project enrollment and runtime secret injection remain. **Do not paste secrets in chat.**

## 1. Android App IDs to Register in Firebase
Create or select one Firebase project and register **both** Android apps:
- **Debug B04 trials:** `com.aixion.controltower.debug`
- **Release builds:** `com.aixion.controltower`

Download `google-services.json` and place it locally (gitignored) at:
```text
mobile/android/app/google-services.json
```
Build with Firebase enabled and the HTTPS API endpoint:
```sh
./gradlew assembleDebug \
  -PAIXION_FIREBASE_CONFIG_ENABLED=true \
  -PAIXION_API_BASE_URL=https://api.aixionlab.com/
```

## 2. Backend Service-Account Permissions (Least Privilege)
In Google Cloud IAM for the same Firebase project:
- Create a dedicated service account (e.g., `poket-fcm-sender`).
- Grant **only** `Firebase Cloud Messaging API Admin` (`roles/firebasecloudmessaging.admin`) — or a custom role with `cloudmessaging.messages.create`.
- Mount the JSON key as a secret file in the hosting dashboard (e.g., `/etc/secrets/firebase-service-account.json`).
- Set environment variables in the host secret manager:
  - `AIXION_PUSH_DISPATCH_ENABLED=true`
  - `AIXION_FCM_PROJECT_ID=<your-firebase-project-id>`
  - `GOOGLE_APPLICATION_CREDENTIALS=/etc/secrets/firebase-service-account.json`

## 3. Privacy & Security Guarantees (Already Verified in Code)
- Backend sends **data-only** FCM HTTP v1 payloads with generic title/body — never raw commands, diffs, tokens, or file paths.
- Android `ApprovalNotificationPreview.fromUntrustedPush()` discards remote title/body text and shows `"Aixion Control Tower"` / `"Approval needed. Open the app to review."`
- `ControlTowerMessagingService` uses `IMPORTANCE_HIGH`, `VISIBILITY_PRIVATE`, and `PendingIntent` deep linking to exact `Route.ApprovalDetail`.
- Opening a notification **never** authorizes an action — it fetches the authoritative approval and `review_fingerprint` from `https://api.aixionlab.com`.
