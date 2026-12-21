# Google Play release

## Already done in the project

| Item | Where |
|---|---|
| App name "Nemis tili", package id `uz.nemistili.app` | `app.json` (the package id can never change after the first upload) |
| Icon, Android adaptive icon, splash screen | `assets/`, drawn by `scripts/make_icons.py` |
| Play icon 512 px, feature graphic 1024×500 | `assets/store/` |
| Build profiles: `preview` = test APK, `production` = Play bundle (AAB) | `eas.json` |
| Microphone permission removed (the app does not record) | `app.json` → `blockedPermissions` |
| Recordings download on demand from Cloudflare R2 (`src/course/audio.ts`), then work offline; no account, no ads, no data collected | see the privacy policy below |

## Steps

1. **Test APK** (installs directly on an Android phone):
   `npx eas-cli@latest build -p android --profile preview` — builds on Expo's servers (about 15 min), gives a download link.
2. **Google Play developer account** — https://play.google.com/console, one-time 25 USD. The owner signs up and pays;
   new personal accounts must run a closed test with at least 12 testers for 14 days before production.
3. **Store bundle:** `npx eas-cli@latest build -p android --profile production` → `.aab`.
4. **Play Console:** create the app, upload the `.aab` to the internal test track (or `npx eas-cli@latest submit -p android`),
   fill in the listing below, the content rating questionnaire, the data-safety form ("no data collected") and the privacy policy URL.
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

## Privacy policy (publish at a public URL, e.g. a GitHub Pages or Netlify page)

> **Nemis tili — Maxfiylik siyosati**
>
> Ilova hech qanday shaxsiy maʼlumot toʻplamaydi va hech kimga yubormaydi. Roʻyxatdan oʻtish yoʻq, reklama yoʻq.
> Internet faqat audio fayllarni yuklab olish uchun ishlatiladi; bunda hech qanday shaxsiy maʼlumot yuborilmaydi. Oʻquv natijalaringiz (bajarilgan mashqlar, oʻrganilgan soʻzlar) faqat telefoningizda saqlanadi
> va ilovani oʻchirsangiz oʻchib ketadi. Savollar uchun: (email).
>
> *The app collects no personal data and sends nothing anywhere. There is no sign-up and no ads. The internet is used only to download the course recordings; no personal data is sent.
> Learning progress is stored only on the device and is deleted with the app.*

When AI features (the backend) are added later, this policy and the data-safety form must be updated.
