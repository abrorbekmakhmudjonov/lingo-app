# What to change, and where, when the environment changes

"Environment" = where the app runs. Look here before you switch from testing to the real app,
or move something (sign-in, recordings, web pages) to a new address.

- **Testing:** Expo Go on your phone, or the browser. Settings come from `mobile/.env` (only on the laptop, never on GitHub).
- **Real app:** the test APK and the Google Play version. Settings come from `mobile/eas.json` and the Expo website (EAS), **not** from `.env`.

## 1. Settings that differ per environment

| Setting | What it does | Testing (`.env`) | Real app |
|---|---|---|---|
| `EXPO_PUBLIC_AUTH_RETURN_URL` | Where Google sends the learner back to after sign-in | `expo` | `nemistili://auth` (already in `eas.json`) |
| `EXPO_PUBLIC_SUPABASE_URL` | Which user database the app uses | set | **to do:** add with `eas env:create` |
| `EXPO_PUBLIC_SUPABASE_PUBLISHABLE_KEY` | Public key for that database | set | **to do:** add with `eas env:create` |

- `expo` means "back to Expo Go". Its address changes at every start, so the app works it out itself.
- After a change in `.env`: restart the app server (new QR code). For the real app: make a new build.
- Everything starting with `EXPO_PUBLIC_` can be read by anyone who has the app. **Never put a password or secret key there.**

## 2. If you change this, also change that

| When you change... | Also change |
|---|---|
| The sign-in return address | Allow the same address in Supabase > Authentication > URL Configuration |
| `scheme` in `app.json` (the `nemistili://` part) | `EXPO_PUBLIC_AUTH_RETURN_URL` in `eas.json`, and the Supabase address list |
| The Supabase project | Both Supabase settings above; run `supabase/delete_account.sql` in the new project; turn Google on there; put its callback URL into Google Cloud > Clients |
| The Expo account | The Expo Go address in the Supabase list (it contains the account name); `owner` and `projectId` in `app.json` |
| Where recordings and web pages are stored (now Cloudflare R2) | `AUDIO_BASE_URL` in `src/course/audio.ts` (still written in the code; the privacy policy link in the app uses it too); home page and privacy policy links in Google Cloud > Branding; the policy link in the Play Console |
| `docs/web/privacy.html` | Upload it again (command in `google-play.md`) |
| The app ID `uz.nemistili.app` | Only possible **before** the first Google Play upload. After that it is permanent |

## 3. Before the app goes online

- [ ] Add the two Supabase settings to EAS
- [ ] Remove the two testing addresses from Supabase (`exps://...on.expo.app/**` and `http://localhost:8081/**`)
- [ ] Give the recordings their own web address: Cloudflare slows down `r2.dev` addresses when many people use them
- [ ] Check that the free Supabase project is awake (it pauses after a week without use)
- [ ] Confirm the app name and the app ID
- [ ] Build a test APK, install it on a phone, and test sign-in, sign-out and downloading a recording

More detail: `google-sign-in.md` (sign-in setup) and `google-play.md` (store release).
