"""Check and export the course data (syllabus.yaml + units/uNN.yaml).

python course/tools/course.py check           # errors fail, warnings are listed
python course/tools/course.py export          # writes course/review/*.md for review
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError, model_validator

COURSE = Path(__file__).resolve().parents[1]
MIN_CORE, MIN_EXTRA = 35, 15
BAD_APOSTROPHES = re.compile(r"['`‘’]")  # Uzbek uses ʻ (U+02BB) and ʼ (U+02BC)
# "heißt, hat geheißen" · "steht auf, ist aufgestanden" · "möchte, –" (no Perfekt)
# reflexive: "lernt sich kennen, hat sich kennengelernt"
VERB_FORMS = re.compile(r"^\S+( \S+){0,2}, ((hat|ist) \S+( \S+){0,2}|–)$")

Pos = Literal[
    "noun", "verb", "adj", "adv", "pron", "prep", "conj", "num", "name", "phrase", "interj"
]


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    de: str
    pos: Pos
    article: Literal["der", "die", "das"] | None = None
    plural: str | None = None
    female: str | None = None
    female_plural: str | None = None
    forms: str | None = None
    uz: str
    ex_de: str
    ex_uz: str
    note: str | None = None

    @model_validator(mode="after")
    def _shape(self) -> Item:
        if self.pos == "noun" and self.article is None:
            raise ValueError("a noun needs an article")
        if self.pos != "noun" and (self.article or self.plural or self.female):
            raise ValueError("article/plural/female are only for nouns")
        if self.pos == "verb" and not (self.forms and VERB_FORMS.match(self.forms)):
            raise ValueError('a verb needs forms like "heißt, hat geheißen"')
        if (self.female is None) != (self.female_plural is None):
            raise ValueError("female and female_plural go together")
        return self


class Unit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit: int
    core: list[Item]
    extra: list[Item]


class SyllabusUnit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: int
    level: Literal["A1", "A2"]
    title_de: str
    title_uz: str
    grammar_de: str
    grammar_uz: str
    can_do_uz: list[str]
    telc: str


class Syllabus(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit_structure: list[dict[str, str]]
    units: list[SyllabusUnit]


def load_yaml(path: Path) -> object:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class Line(BaseModel):
    model_config = ConfigDict(extra="forbid")
    speaker: str | None = None
    de: str
    uz: str


class Gloss(BaseModel):
    model_config = ConfigDict(extra="forbid")
    de: str
    uz: str


class Field(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: str
    value: str
    given: bool = False


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str
    fields: list[Field]


class Text(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: str
    section: Literal["texts", "extra"]
    type: Literal["dialog", "reading"]
    title_de: str
    title_uz: str
    situation_uz: str
    lines: list[Line] = []
    body: list[Line] = []
    form: Form | None = None
    glossary: list[Gloss] = []

    def german(self) -> str:
        parts = [x.de for x in self.lines + self.body]
        if self.form:
            parts += [f"{f.label}: {f.value}" for f in self.form.fields]
        return "\n".join(parts)


class Grammar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title_uz: str
    explanation_uz: str
    table: dict[str, list[list[str]] | list[str]]


class Exercise(BaseModel):
    model_config = ConfigDict(extra="allow")
    id: str
    type: Literal["true_false", "match", "sort", "gap", "choice", "order", "speak", "write", "form"]
    instruction_uz: str
    text: str | None = None
    section: Literal["texts", "telc", "extra"] = "texts"


class TextsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")
    unit: int
    intro: dict[str, str]
    texts: list[Text]
    grammar: list[Grammar]
    exercises: list[Exercise]


def is_extra_exercise(x: Exercise) -> bool:
    return x.section == "extra" or (x.text or "").endswith(("t4", "t5"))


def book_order(texts: TextsFile) -> dict[str, int]:
    """Exercise id -> the number printed in the book ("7-mashq").

    The book shows exercises in this order: after each main text, then grammar,
    then telc, then the extra section. Audio files of listening tasks use the same
    number (uNN-xMM), so the book, the file name and the spoken intro all agree.
    """
    xs = texts.exercises
    order = []
    for t in texts.texts:
        if t.section == "texts":
            order += [x for x in xs if x.text == t.id and x.section != "telc" and not is_extra_exercise(x)]
    order += [x for x in xs if not x.text and x.section == "texts"]
    order += [x for x in xs if x.section == "telc"]
    order += [x for x in xs if is_extra_exercise(x) and x.section != "telc"]
    order += [x for x in xs if x not in order]  # never drop one
    return {x.id: i for i, x in enumerate(order, 1)}


def load() -> tuple[Syllabus, list[Unit]]:
    syllabus = Syllabus.model_validate(load_yaml(COURSE / "syllabus.yaml"))
    paths = sorted((COURSE / "units").glob("u[0-9][0-9].yaml"))
    return syllabus, [Unit.model_validate(load_yaml(p)) for p in paths]


def load_texts(unit: int) -> TextsFile | None:
    path = COURSE / "units" / f"u{unit:02d}.texts.yaml"
    return TextsFile.model_validate(load_yaml(path)) if path.exists() else None


def patterns(item: Item) -> list[str]:
    """Regexes that count as a use of the item in running text."""
    if item.pos == "noun":
        words = [item.de, item.plural, item.female, item.female_plural]
        return [rf"\b{re.escape(w)}\b" for w in words if w]
    if item.pos == "verb":
        if item.de == "sein":
            return [r"\b(bin|bist|ist|sind|seid|war\w*|gewesen)\b"]
        de = item.de.removeprefix("sich ")  # reflexive: "sich treffen" is used as "treffen uns"
        stem = re.sub(r"e?n$", "", de)
        third, perfect = item.forms.split(", ") if item.forms else ("", "")
        third = third.replace(" sich", "")
        perfect = perfect.replace(" sich", "")
        participle = "" if perfect == "–" else perfect.split(" ", 1)[-1]
        out = [rf"\b{re.escape(f)}\w*" for f in (stem, participle) if f]
        if " " in third:  # separable: "steht auf" also matches "stehe … auf" in one sentence
            verb, particle = third.split(" ", 1)
            base = re.sub(r"e?n$", "", de.removeprefix(particle))
            for f in (base, verb):
                out.append(rf"\b{re.escape(f)}\w*\b[^.!?\n]*\b{re.escape(particle)}\b")
        elif third:
            out.append(rf"\b{re.escape(third)}\w*")
        return out
    out = []
    for variant in re.split(r" / | – ", item.de):
        variant = variant.split("…")[0].strip(" !?.,")
        variant = re.sub(r"^(der|die|das) ", "", variant)
        if variant:
            out.append(rf"(?<!\w){re.escape(variant)}(?!\w)")
    return out


def used_in(item: Item, corpus: str) -> bool:
    return any(re.search(p, corpus, re.IGNORECASE) for p in patterns(item))


def tokens(sentence: str) -> list[str]:
    return sorted(re.sub(r"[?!.,]", "", sentence).casefold().split())


def check_texts(unit: Unit, texts: TextsFile, errors: list[str], warnings: list[str]) -> None:
    prefix = f"u{unit.unit:02d}"
    text_ids = {t.id for t in texts.texts}
    uz_strings: list[tuple[str, str]] = [("intro", texts.intro.get("uz", ""))]
    for t in texts.texts:
        if not t.id.startswith(prefix):
            errors.append(f"{t.id}: text id must start with {prefix}")
        if not (t.lines or t.body):
            errors.append(f"{t.id}: text has no lines")
        uz_strings += [(t.id, t.title_uz), (t.id, t.situation_uz)]
        uz_strings += [(t.id, x.uz) for x in t.lines + t.body + t.glossary]
    for g in texts.grammar:
        uz_strings += [("grammar", g.title_uz), ("grammar", g.explanation_uz)]

    for x in texts.exercises:
        data = x.model_extra or {}
        uz_strings.append((x.id, x.instruction_uz))
        if x.text and x.text not in text_ids:
            errors.append(f"{x.id}: unknown text {x.text}")
        for i, it in enumerate(data.get("items", []), 1):
            where = f"{x.id} item {i}"
            if x.type == "gap" and "___" not in it.get("de", ""):
                errors.append(f"{where}: gap item needs ___")
            if x.type == "choice" and it.get("answer") not in it.get("options", []):
                errors.append(f"{where}: answer is not one of the options")
            if x.type == "order" and tokens(" ".join(it["words"])) != tokens(it["answer"]):
                errors.append(f"{where}: words do not make up the answer")
            if x.type == "true_false" and not isinstance(it.get("answer"), bool):
                errors.append(f"{where}: answer must be true or false")
        if x.type in ("speak", "write") and not (data.get("model_de") and data.get("model_uz")):
            errors.append(f"{x.id}: {x.type} task needs model_de and model_uz")
        for key_ in ("model_uz",):
            if key_ in data:
                uz_strings.append((x.id, str(data[key_])))

    for where, value in uz_strings:
        if BAD_APOSTROPHES.search(value):
            errors.append(f"{where}: use ʻ (oʻ, gʻ) or ʼ, not ' or ’ — {value[:40]!r}")

    main = "\n".join(t.german() for t in texts.texts if t.section == "texts")
    everything = "\n".join(t.german() for t in texts.texts)
    for item in unit.core:
        if not used_in(item, main):
            errors.append(f"{item.id} '{item.de}': core item not used in the unit's texts")
    for item in unit.extra:
        if not used_in(item, everything):
            warnings.append(f"{item.id} '{item.de}': extra item not used in any text")


def key(item: Item) -> str:
    return f"{item.article or ''} {item.de}".strip().casefold()


def check() -> int:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        syllabus, units = load()
    except ValidationError as e:
        print(e)
        return 1

    ids = [u.id for u in syllabus.units]
    if ids != list(range(1, len(ids) + 1)):
        errors.append("syllabus unit ids must be 1, 2, 3, … in order")
    if len(ids) != 30:
        warnings.append(f"syllabus has {len(ids)} units, planned 30")

    seen_ids: set[str] = set()
    first_seen: dict[str, str] = {}
    for unit in units:
        if unit.unit not in ids:
            errors.append(f"unit {unit.unit} is not in the syllabus")
        if len(unit.core) < MIN_CORE:
            errors.append(f"unit {unit.unit}: {len(unit.core)} core items, need {MIN_CORE}")
        if len(unit.extra) < MIN_EXTRA:
            errors.append(f"unit {unit.unit}: {len(unit.extra)} extra items, need {MIN_EXTRA}")
        for tier, items in (("c", unit.core), ("e", unit.extra)):
            for n, item in enumerate(items, 1):
                want = f"u{unit.unit:02d}-{tier}{n:02d}"
                if item.id != want:
                    errors.append(f"{item.id}: expected id {want}")
                if item.id in seen_ids:
                    errors.append(f"{item.id}: duplicate id")
                seen_ids.add(item.id)
                for field in ("uz", "ex_uz", "note"):
                    value = getattr(item, field) or ""
                    if field == "note" and not re.search(r"[ʻʼ]|o['‘’`]|g['‘’`]", value):
                        continue
                    if BAD_APOSTROPHES.search(value):
                        errors.append(f"{item.id}.{field}: use ʻ (oʻ, gʻ) or ʼ, not ' or ’")
                k = key(item)
                if k in first_seen:
                    warnings.append(f"{item.id}: '{item.de}' already in {first_seen[k]}")
                else:
                    first_seen[k] = item.id
                if item.pos == "noun":
                    forms = {
                        item.de,
                        item.plural or "",
                        item.female or "",
                        item.female_plural or "",
                    }
                    if not any(f and f in item.ex_de for f in forms):
                        warnings.append(f"{item.id}: example does not contain '{item.de}'")
        try:
            texts = load_texts(unit.unit)
        except (ValidationError, yaml.YAMLError) as e:
            errors.append(f"unit {unit.unit} texts: {e}")
            continue
        if texts is None:
            warnings.append(f"unit {unit.unit}: no texts file yet")
        else:
            check_texts(unit, texts, errors, warnings)

    for w in warnings:
        print("warning:", w)
    for err in errors:
        print("ERROR:", err)
    total = sum(len(u.core) + len(u.extra) for u in units)
    print(
        f"{len(units)} unit file(s), {total} items, "
        f"{len(errors)} error(s), {len(warnings)} warning(s)"
    )
    return 1 if errors else 0


def headword(item: Item) -> str:
    if item.pos == "noun":
        word = f"{item.article} {item.de}"
        word += f", die {item.plural}" if item.plural else " (koʻplik yoʻq)"
        if item.female:
            word += f" / die {item.female}, die {item.female_plural}"
        return word
    if item.pos == "verb":
        return f"{item.de} ({item.forms})"
    return item.de


SECTION_TITLES = {"texts": "Matnlar", "extra": "Qoʻshimcha boʻlim"}


def render_text(t: Text) -> list[str]:
    out = [f"### {t.title_uz} ({t.title_de})", "", f"*{t.situation_uz}*", ""]
    out += ["| | Nemischa | Oʻzbekcha |", "|---|---|---|"]
    for line in t.lines + t.body:
        out.append(f"| {cell(line.speaker or '')} | {cell(line.de)} | {cell(line.uz)} |")
    out.append("")
    if t.form:
        out += [f"**{t.form.title}**", "", "| | |", "|---|---|"]
        out += [f"| {cell(f.label)} | {cell(f.value)} |" for f in t.form.fields]
        out.append("")
    if t.glossary:
        words = "; ".join(f"{g.de} – {g.uz}" for g in t.glossary)
        out += [f"Lugʻat: {words}", ""]
    return out


def render_exercise(x: Exercise) -> list[str]:
    data = x.model_extra or {}
    head = f"**{x.id[-2:].upper()}** ({x.type}"
    head += f", {x.text}" if x.text else ""
    head += ", telc" if x.section == "telc" else ""
    out = [f"{head}) — {x.instruction_uz}", ""]
    for i, it in enumerate(data.get("items", []), 1):
        if x.type == "true_false":
            out.append(f"{i}. {it['de']} → **{'R' if it['answer'] else 'F'}**")
        elif x.type == "order":
            out.append(f"{i}. {' / '.join(it['words'])} → **{it['answer']}**")
        elif x.type == "choice":
            out.append(f"{i}. {it['de']} ({' / '.join(it['options'])}) → **{it['answer']}**")
        else:
            out.append(f"{i}. {it['de']} → **{it['answer']}**")
    for p in data.get("pairs", []):
        out.append(f"- {p['left']} ↔ {p['right']}")
    for group, members in data.get("groups", {}).items():
        out.append(f"- **{group}:** {', '.join(members)}")
    if "source_de" in data:
        out += [f"> {data['source_de']}", ""]
    for f in data.get("fields", []):
        out.append(f"- {f['label']}: {'' if f.get('given') else '→ '}**{f['value']}**")
    if "cues" in data:
        out.append(f"Tayanch: {' · '.join(data['cues'])}")
    if "model_de" in data:
        out += ["", f"Namuna: {data['model_de']}", f"*{data['model_uz']}*"]
    return out + [""]


def render_texts(texts: TextsFile) -> list[str]:
    out = ["## Kirish", "", texts.intro.get("uz", ""), ""]
    for section in ("texts", "extra"):
        chosen = [t for t in texts.texts if t.section == section]
        if section == "extra":
            out += ["## Grammatika", ""]
            for g in texts.grammar:
                header = g.table["header"]
                rows = g.table["rows"]
                out += [f"### {g.title_uz}", "", g.explanation_uz, ""]
                out += ["| " + " | ".join(map(str, header)) + " |"]
                out += ["|" + "---|" * len(header)]
                out += ["| " + " | ".join(map(str, r)) + " |" for r in rows]
                out.append("")
            out += ["## Mashqlar", ""]
            for x in texts.exercises:
                if x.section != "extra" and not (x.text or "").endswith(("t4", "t5")):
                    out += render_exercise(x)
        out += [f"## {SECTION_TITLES[section]}", ""]
        for t in chosen:
            out += render_text(t)
    extra_ex = [
        x for x in texts.exercises if x.section == "extra" or (x.text or "").endswith(("t4", "t5"))
    ]
    for x in extra_ex:
        out += render_exercise(x)
    return out


def cell(text: str | None) -> str:
    return (text or "").replace("|", "\\|")


def export() -> int:
    syllabus, units = load()
    out = COURSE / "review"
    out.mkdir(exist_ok=True)

    lines = ["# Kurs rejasi — Nemis tili A1–A2 (telc)", ""]
    lines += ["| # | Daraja | Mavzu | Grammatika | telc |", "|---|---|---|---|---|"]
    for u in syllabus.units:
        lines.append(
            f"| {u.id} | {u.level} | **{cell(u.title_uz)}** ({cell(u.title_de)}) "
            f"| {cell(u.grammar_uz)} | {cell(u.telc)} |"
        )
    (out / "syllabus.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    by_id = {u.id: u for u in syllabus.units}
    for unit in units:
        meta = by_id[unit.unit]
        lines = [
            f"# {unit.unit}-dars: {meta.title_uz} ({meta.title_de}) — {meta.level}",
            "",
            f"**Grammatika:** {meta.grammar_uz}  ",
            f"**Maqsadlar:** {'; '.join(meta.can_do_uz)}  ",
            f"**telc:** {meta.telc}",
            "",
        ]
        for title, items in (("Asosiy soʻzlar", unit.core), ("Qoʻshimcha soʻzlar", unit.extra)):
            lines += [f"## {title} ({len(items)})", ""]
            lines += ["| # | Nemischa | Oʻzbekcha | Misol | Izoh |", "|---|---|---|---|---|"]
            for item in items:
                lines.append(
                    f"| {item.id[-3:]} | **{cell(headword(item))}** | {cell(item.uz)} "
                    f"| {cell(item.ex_de)}<br>*{cell(item.ex_uz)}* | {cell(item.note)} |"
                )
            lines.append("")
        texts = load_texts(unit.unit)
        if texts:
            lines += render_texts(texts)
        (out / f"u{unit.unit:02d}.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "check"
    sys.exit({"check": check, "export": export}[command]())
