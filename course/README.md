# Course: German A1–A2 for Uzbek speakers (telc)

One source of truth for the book and the app.

```
syllabus.yaml     30 units: topic, grammar, can-do goals, telc skill
units/uNN.yaml    word list per unit: 35+ core, 15+ extra
tools/course.py   check (schema, ids, counts, duplicates, Uzbek ʻ/ʼ) and export
tools/book.py     print PDFs: book pages and vocabulary bank (Segoe UI from C:\Windows\Fonts)
review/           generated Markdown for review — do not edit; edit the YAML
build/            generated PDFs (not in git)
```

```powershell
backend\.venv\Scripts\python course\tools\course.py check
backend\.venv\Scripts\python course\tools\course.py export
backend\.venv\Scripts\python course\tools\book.py units 1 2    # book pages, units 1–2
backend\.venv\Scripts\python course\tools\book.py vocab 1 15   # vocabulary bank, units 1–15
backend\.venv\Scripts\python course\tools\audio.py plan 1 15   # audio dry run, no API calls
backend\.venv\Scripts\python course\tools\audio.py build 1 1   # MP3s -> build\audio\uNN-tK.mp3
```

Audio uses Google Cloud Text-to-Speech. Put the key in the repo's `.env` as
`GOOGLE_TTS_API_KEY=…` (never in code or chat). Voices per character are in
`audio_cast.yaml`; sentences are cached, so a rebuild only pays for changed lines.

Roles: German grammar, articles, plurals and verb forms are checked by Claude;
naturalness and flow of the Uzbek and of the course are reviewed by the author.
