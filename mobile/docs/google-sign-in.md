# Google sign-in: one-time setup

The code is ready. It switches on when `mobile/.env` holds two values from Supabase.
Until then the app runs in guest mode ("Mehmon").

## 1. Supabase (keeps the user list, free plan)
1. Create an account at https://supabase.com and a **New project** (name `nemis-tili`, region Frankfurt).
   Save the database password in a safe place.
2. **Authentication > Sign In / Providers > Google**: leave this page open. It shows a
   **Callback URL** like `https://xxxx.supabase.co/auth/v1/callback`. Copy it.

## 2. Google (allows the "sign in with Google" button)
1. Open https://console.cloud.google.com and create a project `Nemis tili`.
2. **Google Auth Platform**: fill in the app name and your email, audience **External**.
3. **Clients > Create client**, type **Web application**. Under *Authorised redirect URIs*
   paste the Callback URL from Supabase.
4. Google shows a **Client ID** and a **Client secret**. Paste both into the Supabase Google page,
   turn Google on and save. Do not put the secret anywhere else (not in the app, chat or GitHub).
5. In "Testing", only the test users you add can sign in. **Audience > Publish app** opens it to everyone (done 29 Dec 2026).

## 3. Where Supabase may send people back
**Authentication > URL Configuration > Redirect URLs**, add:

| Address | For |
|---|---|
| `nemistili://**` | the real app |
| `exps://c-shoxboz34-*.on.expo.app/**` | testing in Expo Go (this Expo account's tunnel only). **Remove before launch** |
| `http://localhost:8081/**` | testing in the browser. **Remove before launch** |

## 4. Connect the app
1. Copy `mobile/.env.example` to `mobile/.env`.
2. From **Project Settings > API Keys** paste the project URL and the **publishable** key
   (never the secret key). Restart `npx expo start`.
3. For store builds, add the same two values with `eas env:create`.

Users then appear in Supabase under **Authentication > Users**.

## Before the Google Play launch
- Privacy policy and data form: the app now collects name, email and photo.
- Account deletion: Profil > Akkauntni oʻchirish calls `supabase/delete_account.sql` (already installed in Supabase).
- Free Supabase projects are paused after a week without use.

## Changing the return address

After Google, the learner is sent back to the address in `EXPO_PUBLIC_AUTH_RETURN_URL`:

| Where | Value |
| --- | --- |
| Testing in Expo Go (`mobile/.env`) | `expo` |
| Real app (`mobile/eas.json`) | `nemistili://auth` |

To use another address, change the value there and allow the same address in Supabase
(Authentication > URL Configuration). Restart the app server after changing `.env`; a real app needs a new build.

Everything else that changes between testing and the real app: `environments.md`.
