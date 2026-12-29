# How the code is organised

```
lingo-app/
  course/                 the course itself: 30 units as text files + the book tools
    tools/app_export.py   turns the course into data for the app
  mobile/                 the phone app
    assets/course/        course data made by app_export.py (one JSON file per unit)
    assets/art/           unit pictures
    src/
      app/                SCREENS: every file is one screen, the file name is its address
        _layout.tsx         frame around all screens
        index.tsx           Home
        vocabulary.tsx      Vocabulary          vocab/[level].tsx   its A1 / A2 page
        learn.tsx           Learn               learn/[level].tsx   its A1 / A2 page
        profile.tsx         Profile             stats.tsx           Statistics
        auth.tsx            return page after Google sign-in
        unit/[n]/           inside a unit: page, text, grammar, words, exercise
      components/         BUILDING BLOCKS used by many screens
        ui.tsx              colours, buttons, cards, audio player
        Shell.tsx           page frame, violet card, list row
        TabBar.tsx          bottom menu
      course/             RULES AND DATA: scores, progress, counting, audio download
      auth/               Google sign-in
    docs/                 guides and store texts
  backend/, evals/        an earlier experiment with AI word packs; the app does not use it
```

Example: tapping "Tekshirish" in an exercise runs `app/unit/[n]/exercise/[id].tsx`, which saves the
score through `course/progress.tsx`; Home and Statistics read it from there.

## Tools
| Tool | What it does |
|---|---|
| React Native + Expo | one code base for Android, iPhone and web |
| TypeScript | JavaScript that finds mistakes before the app runs |
| Expo Router | files in `src/app` become screens |
| AsyncStorage | saves progress on the phone |
| Cloudflare R2 | stores the 151 recordings |
| Supabase | Google sign-in and the user list |
| EAS | builds the installable app in the cloud |
| Git + GitHub | history and backup of every change |

## How we work
- **Scrum-style**: 2-week sprints and a task board (To do, In progress, Done).
- **Reusable parts**: a button or card is written once, so one fix works everywhere.
- **Data apart from code**: lessons are data files; new units need no new code.
- **Offline first**: lessons and progress work without internet or an account.
- **Check before saving**: `npx tsc --noEmit`, `npx expo-doctor`, then a test in the browser and on the phone.
