# Course: German A1–A2 for Uzbek speakers (telc)

One source of truth for the book and the app.

```
syllabus.yaml     30 units: topic, grammar, can-do goals, telc skill
units/uNN.yaml    word list per unit: 35+ core, 15+ extra
tools/course.py   check (schema, ids, counts, duplicates, Uzbek ʻ/ʼ) and export
review/           generated Markdown for review — do not edit; edit the YAML
```

```powershell
backend\.venv\Scripts\python course\tools\course.py check
backend\.venv\Scripts\python course\tools\course.py export
```

Roles: German grammar, articles, plurals and verb forms are checked by Claude;
naturalness and flow of the Uzbek and of the course are reviewed by the author.
