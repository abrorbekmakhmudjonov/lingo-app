# Google Play release

## Already done in the project

| Item | Where |
|---|---|
| App name "Nemis tili", package id `uz.nemistili.app` | `app.json` (the package id can never change after the first upload) |
| Icon, Android adaptive icon, splash screen | `assets/`, drawn by `scripts/make_icons.py` |
| Play icon 512 px, feature graphic 1024×500 | `assets/store/` |
| Build profiles: `preview` = test APK, `production` = Play bundle (AAB) | `eas.json` |
| Microphone permission removed (the app does not record) | `app.json` → `blockedPermissions` |
| Recordings download on demand from Cloudflare R2 (`src/course/audio.ts`), then work offline; no ads; Google sign-in is optional | see the privacy policy below |

## Steps

1. **Test APK** (installs directly on an Android phone):
   `npx eas-cli@latest build -p android --profile preview` — builds on Expo's servers (about 15 min), gives a download link.
2. **Google Play developer account** — https://play.google.com/console, one-time 25 USD. The owner signs up and pays;
   new personal accounts must run a closed test with at least 12 testers for 14 days before production.
3. **Store bundle:** `npx eas-cli@latest build -p android --profile production` → `.aab`.
4. **Play Console:** create the app, upload the `.aab` to the internal test track (or `npx eas-cli@latest submit -p android`),
   fill in the listing below, the content rating questionnaire, the data-safety form (answers below) and the privacy policy URL.
5. Screenshots: at least 2 phone screenshots (take them from the test APK).

## Store listing (Uzbek)

**Title (max 30):** Nemis tili — A1–A2

**Short description (max 80):** Nemis tilini noldan A2 gacha: audio, mashqlar, soʻz kartochkalari.

**Full description:**

Nemis tilini oʻzbek tilida oʻrganing — boshlangʻich (A1) darajadan A2 gacha.

• 30 dars: salomlashishdan ish, sayohat va kundalik hayotgacha
• Har bir darsda dialog va matnlar — nemis tilida ovoz bilan, istalgan gapga bossangiz tarjimasi chiqadi
• Tushunarli grammatika jadvallar bilan
• Mashqlar: toʻgʻri/notoʻgʻri, boʻsh joyni toʻldirish, soʻz tartibi, moslashtirish va boshqalar — javoblar darhol tekshiriladi
• telc imtihoniga tayyorlov mashqlari (Sprechen, Schreiben, Hören, Lesen)
• Soʻz kartochkalari: har bir darsning asosiy soʻzlari misollar bilan
• Audio tezligi: 1× dan 2× gacha, istalgan joyiga barmoq bilan oʻtish
• Audio bir marta yuklab olinadi, keyin internetsiz ishlaydi; roʻyxatdan oʻtish shart emas

Kitob bilan birga yoki alohida foydalanish mumkin.

**Category:** Education · **Contact email:** (owner's) · **Tags:** til oʻrganish, nemis tili, Deutsch

## Privacy policy

The text is `docs/web/privacy.html` (Uzbek and English). Online since 29 Dec 2026 at
https://pub-15012c599e97425986596848624bceb9.r2.dev/privacy.html (already entered in Google Cloud > Branding; the Play Console
needs it too). After changing the file, upload it again:
`npx wrangler r2 object put nemis-tili-audio/privacy.html --file docs/web/privacy.html --content-type "text/html; charset=utf-8" --remote`

## Data-safety form

| Question | Answer |
|---|---|
| Does the app collect user data? | Yes, only if the learner signs in with Google |
| Data types | Name, email address, user IDs, photos (profile photo) |
| Shared with other companies? | No (Supabase, Google and Cloudflare only work for us as service providers) |
| Encrypted in transit? | Yes |
| Can users ask for deletion? | Yes: Profil > Akkauntni oʻchirish in the app, or by email (see the privacy policy page) |
| Is the data required? | No, sign-in is optional |
| Purpose | App functionality, account management |

Learning progress stays on the phone. When progress sync or AI features are added, update the policy and this form.
