# CampusShare

Live demo: https://campus-share-orpin.vercel.app/

## Authentication setup

CampusShare uses Firebase Authentication with email/password accounts. Only
`@agu.edu.tr` addresses can create an application session; email verification is
not required in the current prototype.

1. Enable **Email/Password** in Firebase Console → Authentication → Sign-in method.
2. Create a Firebase Web App in Project Settings.
3. Add the Vercel deployment domain to Authentication → Settings → Authorized domains.
4. Add these Vercel environment variables and redeploy:

```text
FIREBASE_WEB_API_KEY
FIREBASE_AUTH_DOMAIN
FIREBASE_PROJECT_ID
FIREBASE_APP_ID
```

The existing `FIREBASE_SERVICE_ACCOUNT_JSON` remains server-only and must never be
exposed in client-side configuration.
