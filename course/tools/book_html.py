"""Build book pages as HTML + CSS, paginated by Paged.js and printed to PDF by Chrome.

python course/tools/book_html.py units 1 1    # -> course/build/kitob_01-01.html and .pdf
python course/tools/book_html.py units 1 1 --html-only
python course/tools/book_html.py units 1 1 --print       # printer's PDF: 3 mm bleed + crop marks

Design: cream paper, teal + coral, Fraunces/Literata/Inter. Each section opens with a
full-width colour band; the content runs in two columns to use the page fully. A tab on
the outer page edge shows the unit number (visible on a closed book). Pictures are small
monoline drawings in the two colours: one per section and one per text.
Fonts (OFL) and Paged.js are bundled in course/assets, so a build needs no internet.
Pages are A4 with mirrored margins; each unit starts on a right-hand page. QR codes next
to audio open that track in the app; the link pattern is in course/book.yaml.
Printing uses print_pdf.mjs (Node + headless Chrome/Edge), which waits for Paged.js to finish.
"""

from __future__ import annotations

import os
import subprocess
import sys
from html import escape
from pathlib import Path
from typing import Any

import segno
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from course import (
    COURSE,
    Exercise,
    Grammar,
    Item,
    Text,
    TextsFile,
    Unit,
    book_order,
    headword,
    is_extra_exercise,
    load,
    load_texts,
)

BUILD = COURSE / "build"
ASSETS = COURSE / "assets"
SETTINGS: dict[str, Any] = yaml.safe_load((COURSE / "book.yaml").read_text(encoding="utf-8"))
CHROME = [
    Path(os.environ.get("PROGRAMFILES", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)")) / "Microsoft/Edge/Application/msedge.exe",
]


def e(text: object) -> str:
    return escape(str(text), quote=True)


# --------------------------------------------------------------------------- icons
# 24×24 line icons, stroke = currentColor. Used inline before titles.

ICONS = {
    "audio": '<path d="M4 9.5h3l4.5-4v13L7 14.5H4z"/><path d="M15 9a4 4 0 0 1 0 6M17.5 6.5a7.5 7.5 0 0 1 0 11"/>',
    "vocab": '<path d="M5 4.5h9.5a3 3 0 0 1 3 3V20H8a3 3 0 0 1-3-3z"/><path d="M5 17a3 3 0 0 1 3-3h9.5"/><path d="M9 8h5M9 10.8h3"/>',
    "grammar": '<rect x="3" y="8" width="5.5" height="8" rx="1.2"/><rect x="9.25" y="8" width="5.5" height="8" rx="1.2" fill="currentColor" fill-opacity=".18"/><rect x="15.5" y="8" width="5.5" height="8" rx="1.2"/>',
    "exercise": '<path d="M15.5 4.5l4 4L9 19H5v-4z"/><path d="M13 7l4 4"/>',
    "speak": '<rect x="9" y="3.5" width="6" height="10" rx="3"/><path d="M6 11a6 6 0 0 0 12 0M12 17v3.5M9 20.5h6"/>',
    "read": '<path d="M3.5 6c3-1 6-1 8.5 1 2.5-2 5.5-2 8.5-1v12c-3-1-6-1-8.5 1-2.5-2-5.5-2-8.5-1z"/><path d="M12 7v12"/>',
    "check": '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M8 12.5l2.8 2.8L16.5 9"/>',
    "key": '<circle cx="8" cy="12" r="3.5"/><path d="M11.5 12H20M17 12v3M20 12v2"/>',
}


def icon(name: str, cls: str = "ico") -> str:
    return (
        f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>'
    )


def qr(target: str, label: str) -> str:
    """A QR code that opens `target` (an audio or unit id such as u01-t1) in the app."""
    link = SETTINGS["app_link"].format(id=target)
    svg = segno.make(link, error="m").svg_inline(scale=1, border=0, dark="#1d2529", omitsize=True)
    return f'<figure class="qr">{svg}<figcaption>{e(label)}</figcaption></figure>'


# --------------------------------------------------------------------------- heading drawings
# Small monoline drawings beside section headings. Accent line, one warm spot.

DRAW = {
    # two speech bubbles
    "texts": """<svg viewBox="0 0 120 64" class="draw"><path d="M8 10h52a6 6 0 0 1 6 6v18a6 6 0 0 1-6 6H26l-10 9v-9h-8a6 6 0 0 1-6-6V16a6 6 0 0 1 6-6z"/>
<path d="M60 26h50a6 6 0 0 1 6 6v16a6 6 0 0 1-6 6h-6v8l-10-8H60a6 6 0 0 1-6-6V32a6 6 0 0 1 6-6z" class="warm"/>
<circle cx="22" cy="25" r="2" class="dot"/><circle cx="34" cy="25" r="2" class="dot"/><circle cx="46" cy="25" r="2" class="dot"/></svg>""",
    # the verb sits in position 2
    "grammar": """<svg viewBox="0 0 120 64" class="draw"><rect x="6" y="22" width="30" height="22" rx="4"/><rect x="45" y="22" width="30" height="22" rx="4" class="warm"/>
<rect x="84" y="22" width="30" height="22" rx="4"/><path d="M60 6v10M55 11l5 5 5-5"/><text x="60" y="38" class="lbl">2</text></svg>""",
    # microphone on a stand
    "telc": """<svg viewBox="0 0 120 64" class="draw"><rect x="50" y="4" width="20" height="32" rx="10"/><path d="M42 26a18 18 0 0 0 36 0M60 44v12M48 58h24"/>
<path d="M24 20a14 14 0 0 1 0 16M16 14a24 24 0 0 1 0 28M96 20a14 14 0 0 0 0 16M104 14a24 24 0 0 0 0 28" class="warm"/></svg>""",
    # a piyola of tea and an open book: self-study
    "extra": """<svg viewBox="0 0 120 64" class="draw"><path d="M8 30c8-3 17-3 24 2 7-5 16-5 24-2v24c-8-3-17-3-24 2-7-5-16-5-24-2z"/><path d="M32 32v24"/>
<path d="M70 38h40c0 10-8 18-20 18s-20-8-20-18z" class="warm"/><path d="M66 58h48"/><path d="M82 30c-3-4 3-6 0-10M92 30c-3-4 3-6 0-10M102 30c-3-4 3-6 0-10"/></svg>""",
    # stacked word cards
    "words": """<svg viewBox="0 0 120 64" class="draw"><rect x="26" y="6" width="58" height="34" rx="4" transform="rotate(-8 55 23)"/>
<rect x="34" y="16" width="58" height="34" rx="4" class="warm" transform="rotate(4 63 33)"/><text x="63" y="39" class="lbl" style="font-size:17px" transform="rotate(4 63 33)">Aa</text></svg>""",
    "key": """<svg viewBox="0 0 120 64" class="draw"><circle cx="38" cy="32" r="14"/><circle cx="38" cy="32" r="5" class="warm"/><path d="M52 32h52M92 32v10M102 32v7"/></svg>""",
}

# Small drawing beside each text title, by kind of text.
KIND_DRAW = {
    "dialog": """<svg viewBox="0 0 64 48" class="draw kind-draw"><path d="M6 6h30a5 5 0 0 1 5 5v11a5 5 0 0 1-5 5H18l-7 6v-6H6a5 5 0 0 1-5-5V11a5 5 0 0 1 5-5z"/>
<path d="M30 22h27a5 5 0 0 1 5 5v9a5 5 0 0 1-5 5h-3v5l-6-5H30a5 5 0 0 1-5-5v-9a5 5 0 0 1 5-5z" class="warm"/></svg>""",
    "reading": """<svg viewBox="0 0 64 48" class="draw kind-draw"><path d="M4 10c9-3 19-3 28 3 9-6 19-6 28-3v32c-9-3-19-3-28 3-9-6-19-6-28-3z"/>
<path d="M32 13v32"/><path d="M10 19h15M10 25h15M10 31h11" class="warm"/><path d="M39 19h15M39 25h15M39 31h11"/></svg>""",
    "form": """<svg viewBox="0 0 64 48" class="draw kind-draw"><rect x="14" y="4" width="36" height="42" rx="3"/><path d="M24 4v-1h16v1"/>
<path d="M20 15h10M20 24h10M20 33h10"/><path d="M34 15h10M34 24h10M34 33h10" class="warm"/></svg>""",
}

# Opener drawing: "Hallo!" and "Salom!" in two bubbles, a small waving hand.
OPENER_DRAW = """<svg viewBox="0 0 220 120" class="draw opener-draw">
<path d="M14 18h104a10 10 0 0 1 10 10v30a10 10 0 0 1-10 10H48l-18 16V68H14A10 10 0 0 1 4 58V28a10 10 0 0 1 10-10z"/>
<text x="66" y="52" class="big">Hallo!</text>
<path d="M112 58h94a10 10 0 0 1 10 10v26a10 10 0 0 1-10 10h-12v14l-18-14h-64a10 10 0 0 1-10-10V68a10 10 0 0 1 10-10z" class="warm"/>
<text x="154" y="88" class="mid">Salom!</text>
<path d="M150 22c3-6 9-8 14-6M172 10c4 2 6 6 6 11M160 8c4-3 9-3 13-1" class="thin"/>
</svg>"""

# --------------------------------------------------------------------------- unit-specific figure

GREETING_TIMES = [  # (from, to, German, Uzbek, colour class)
    (5, 11, "Guten Morgen!", "Xayrli tong", "c1"),
    (11, 18, "Guten Tag!", "Xayrli kun", "c2"),
    (18, 22, "Guten Abend!", "Xayrli kech", "c3"),
    (22, 24, "Gute Nacht!", "Xayrli tun", "c4"),
]


def greeting_timeline() -> str:
    """A thin 24-hour bar: which greeting at which time. Only shown for unit 1."""
    w = 600
    x = lambda h: h / 24 * w
    bars, labels = [], []
    for a, b, de, uz, c in GREETING_TIMES:
        bars.append(f'<rect x="{x(a):.1f}" y="22" width="{x(b) - x(a):.1f}" height="8" class="{c}"/>')
        night = de == "Gute Nacht!"  # label it on the 0–5 segment, where there is room
        cx = x(2.5) if night else (x(a) + x(b)) / 2
        anchor = "middle"
        labels.append(
            f'<text x="{cx:.1f}" y="50" text-anchor="{anchor}" class="de">{e(de)}</text>'
            f'<text x="{cx:.1f}" y="67" text-anchor="{anchor}" class="uz">{e(uz)}</text>'
        )
    bars.insert(0, f'<rect x="0" y="22" width="{x(5):.1f}" height="8" class="c4"/>')
    ticks = "".join(
        f'<text x="{x(h):.1f}" y="15" text-anchor="{"start" if h == 0 else "end" if h == 24 else "middle"}" class="t">{h}</text>'
        for h in (0, 5, 11, 18, 22, 24)
    )
    return (
        '<figure class="timeline"><figcaption>Kun davomida salomlashish</figcaption>'
        f'<svg viewBox="0 0 {w} 72">{ticks}{"".join(bars)}{"".join(labels)}</svg>'
        '<p class="fignote"><span class="de">Hallo!</span> va <span class="de">Tschüss!</span> — istalgan vaqtda, norasmiy.</p>'
        "</figure>"
    )


FIGURES = {1: greeting_timeline}

# --------------------------------------------------------------------------- texts


def render_text(t: Text, number: str, audio: bool = True) -> str:
    kind = "speak" if t.type == "dialog" else "read"
    out = [f'<article class="text" id="{e(t.id)}">']
    out.append('<header class="text-head"><div class="text-title">')
    if audio:
        out.append(f'<span class="audio">{icon("audio")}Audio {e(number)}</span>')
    out.append(f'<h3>{icon(kind, "ico kind")}<span class="de">{e(t.title_de)}</span></h3>')
    out.append(f'<p class="title-uz">{e(t.title_uz)}</p>')
    out.append(f'<p class="situation">{e(t.situation_uz)}</p></div>')
    out.append(KIND_DRAW["form" if t.form else t.type])
    if audio:  # the file is course/build/audio/<text id>.mp3
        out.append(qr(t.id, "Tinglash"))
    out.append("</header>")
    if t.form:
        rows = "".join(f"<tr><th>{e(f.label)}</th><td class='de'>{e(f.value)}</td></tr>" for f in t.form.fields)
        out.append(f'<table class="form"><caption>{e(t.form.title)}</caption>{rows}</table>')
    if t.lines:
        out.append('<div class="dialog">')
        for line in t.lines:
            out.append(f'<div class="who">{e(line.speaker or "")}</div><div class="de">{e(line.de)}</div>')
        out.append("</div>")
    if t.body:
        out.append('<div class="reading de">' + "".join(f"<p>{e(x.de)}</p>" for x in t.body) + "</div>")
    if t.glossary:
        items = "".join(f'<li><span class="de">{e(g.de)}</span> — {e(g.uz)}</li>' for g in t.glossary)
        out.append(f'<aside class="gloss"><h4>{icon("vocab")}Lugʻat</h4><ul>{items}</ul></aside>')
    out.append("</article>")
    return "".join(out)


# --------------------------------------------------------------------------- exercises


def letters(n: int) -> list[str]:
    return [chr(ord("a") + i) for i in range(n)]


def blank(sentence: str) -> str:
    return e(sentence).replace("___", '<span class="blank"></span>')


def render_exercise(x: Exercise, n: int, unit: int, answers: list[tuple[str, str]]) -> str:
    data: dict[str, Any] = x.model_extra or {}
    items = data.get("items", [])
    telc = x.section == "telc"
    hearing = "Hören" in x.instruction_uz
    tag = '<span class="telc">telc</span>' if telc else ""
    ico = icon("speak") if x.type == "speak" else icon("exercise")
    out = [f'<section class="ex{" ex-telc" if telc else ""}">',
           f'<h4 class="ex-head">{ico}<b>{n}-mashq</b>{tag}<span class="instr">{e(x.instruction_uz)}</span></h4>']
    key = ""
    if "source_de" in data and not hearing:
        out.append(f'<p class="source de">{e(data["source_de"])}</p>')
    if hearing and "source_de" in data:  # audio.py names the file after the book number
        out.append(f'<div class="ex-audio"><p class="audio">{icon("audio")}Audio: {n}-mashq</p>'
                   f'{qr(f"u{unit:02d}-x{n:02d}", "Tinglash")}</div>')
    elif hearing:
        out.append(f'<p class="audio">{icon("audio")}Audio: {n}-mashq</p>')

    if x.type == "true_false":
        rows = "".join(
            f'<li><span class="de">{e(it["de"])}</span><span class="box"></span><span class="box"></span></li>' for it in items
        )
        out.append(f'<ol class="tf"><li class="tf-head"><span></span><span>R</span><span>F</span></li>{rows}</ol>')
        key = ", ".join(f"{i} {'R' if it['answer'] else 'F'}" for i, it in enumerate(items, 1))
    elif x.type == "match":
        pairs = data["pairs"]
        right = sorted({p["right"] for p in pairs}, key=str.casefold)
        tags = letters(len(right))
        left = "".join(f'<li><span class="de">{e(p["left"])}</span><span class="blank short"></span></li>' for p in pairs)
        rlist = "".join(f'<li><b>{t})</b> <span class="de">{e(r)}</span></li>' for t, r in zip(tags, right, strict=True))
        out.append(f'<div class="match"><ol>{left}</ol><ul>{rlist}</ul></div>')
        key = ", ".join(f"{i} {tags[right.index(p['right'])]}" for i, p in enumerate(pairs, 1))
    elif x.type == "sort":
        groups: dict[str, list[str]] = data["groups"]
        words = sorted((w for ws in groups.values() for w in ws), key=str.casefold)
        out.append('<p class="bank">' + "".join(f'<span class="de">{e(w)}</span>' for w in words) + "</p>")
        rows = max(len(v) for v in groups.values())
        cols = "".join(
            f'<div><h5 class="de">{e(g)}</h5>' + '<span class="line"></span>' * rows + "</div>" for g in groups
        )
        out.append(f'<div class="sort" style="--n:{len(groups)}">{cols}</div>')
        key = "; ".join(f"{g}: {', '.join(v)}" for g, v in groups.items())
    elif x.type in ("gap", "choice"):
        lis = []
        for it in items:
            opts = ""
            if x.type == "choice":
                opts = '<span class="opts">' + "".join(
                    f"<span><b>{t})</b> <span class='de'>{e(o)}</span></span>"
                    for t, o in zip(letters(len(it["options"])), it["options"], strict=True)
                ) + "</span>"
            lis.append(f'<li><span class="de">{blank(it["de"])}</span>{opts}</li>')
        out.append(f'<ol class="gap">{"".join(lis)}</ol>')
        key = "; ".join(f"{i} {it['answer']}" for i, it in enumerate(items, 1))
    elif x.type == "order":
        lis = "".join(
            '<li><span class="chips">' + "".join(f'<span class="de">{e(w)}</span>' for w in it["words"])
            + '</span><span class="line"></span></li>'
            for it in items
        )
        out.append(f'<ol class="order">{lis}</ol>')
        key = "; ".join(f"{i} {it['answer']}" for i, it in enumerate(items, 1))
    elif x.type == "form":
        rows = "".join(
            f"<tr><th>{e(f['label'])}</th><td class='de'>{e(f['value']) if f.get('given') else ''}</td></tr>"
            for f in data["fields"]
        )
        out.append(f'<table class="form fill">{rows}</table>')
        key = "; ".join(f"{f['label']}: {f['value']}" for f in data["fields"] if not f.get("given"))
    elif x.type in ("speak", "write"):
        cues = data.get("cues", [])
        if cues:
            out.append('<p class="cues">' + "".join(f'<span class="de">{e(c)}</span>' for c in cues) + "</p>")
        if x.type == "write":
            out.append('<div class="lines">' + '<span class="line"></span>' * 5 + "</div>")
        key = f"Namuna: {data['model_de']}"
    if "glossary" in data:
        gl = "; ".join(f"<span class='de'>{e(g['de'])}</span> — {e(g['uz'])}" for g in data["glossary"])
        out.append(f'<p class="ex-gloss">{icon("vocab")}{gl}</p>')
    answers.append((f"{n}-mashq", key))
    if hearing and "source_de" in data:
        answers.append((f"{n}-mashq (audio matni)", data["source_de"]))
    out.append("</section>")
    return "".join(out)


# --------------------------------------------------------------------------- grammar


def common_prefix(words: list[str]) -> str:
    if not words:
        return ""
    p = os.path.commonprefix(words)
    return p if len(p) >= 3 else ""


def render_grammar(g: Grammar) -> str:
    header: list[str] = g.table["header"]  # type: ignore[assignment]
    rows: list[list[str]] = g.table["rows"]  # type: ignore[assignment]
    verb_col = next((i for i, h in enumerate(header) if "feʼl" in h), None)
    out = [f'<section class="grammar"><h3>{icon("grammar")}{e(g.title_uz)}</h3><p>{e(g.explanation_uz)}</p>']
    if verb_col is not None:
        # word-order table: show slots, the verb slot highlighted
        head = "".join(f'<span class="{"v" if i == verb_col else ""}">{e(h)}</span>' for i, h in enumerate(header))
        body = "".join(
            '<div class="slots">' + "".join(
                f'<span class="de{" v" if i == verb_col else ""}">{e(c)}</span>' for i, c in enumerate(r)
            ) + "</div>"
            for r in rows
        )
        out.append(f'<div class="wordorder"><div class="slots head">{head}</div>{body}</div>')
    else:
        # conjugation-style table: highlight the ending after a shared stem
        cols = list(zip(*rows, strict=True))
        stems = [common_prefix(list(c)) if i else "" for i, c in enumerate(cols)]
        th = "".join(f"<th>{e(h)}</th>" for h in header)
        trs = []
        for r in rows:
            tds = []
            for i, c in enumerate(r):
                if i == 0:
                    tds.append(f"<td>{e(c)}</td>")
                elif stems[i]:
                    tds.append(f'<td class="de">{e(stems[i])}<em>{e(c[len(stems[i]):])}</em></td>')
                else:
                    tds.append(f'<td class="de">{e(c)}</td>')
            trs.append("<tr>" + "".join(tds) + "</tr>")
        out.append(f'<table class="conj"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table>')
        if any(stems):
            out.append('<p class="fignote">Rangli harflar — qoʻshimcha. Oʻzak oʻzgarmaydi.</p>')
    out.append("</section>")
    return "".join(out)


# --------------------------------------------------------------------------- unit


def section_head(letter: str, title: str, drawing: str, extra_cls: str = "") -> str:
    """A full-width colour band: letter, title and the section's line drawing."""
    return (
        f'<header class="sec {extra_cls}"><div>' + (f'<span class="sec-letter">{e(letter)}</span>' if letter else "") +
        f'<h2>{e(title)}</h2></div>{DRAW[drawing]}</header>'
    )


def section(letter: str, title: str, drawing: str, body: list[str], extra_cls: str = "") -> str:
    """A band head, then the section's content in two columns."""
    return f'<section class="part">{section_head(letter, title, drawing, extra_cls)}<div class="cols">{"".join(body)}</div></section>'


def word_rows(items: list[Item]) -> str:
    return "".join(
        f'<tr><td class="de">{e(headword(i))}</td><td>{e(i.uz)}</td></tr>' for i in items
    )


PRINT_ART = False  # set by build_units: the print PDF uses the 300 dpi files in art/openers/print


def opener_art(n: int) -> str:
    """The unit's opener picture (chosen in book.yaml), full text width; "" if none."""
    name = (SETTINGS.get("openers") or {}).get(n)
    if not name:
        return ""
    rel = f"print/{name}" if PRINT_ART else name
    path = COURSE / "art" / "openers" / rel
    if not path.exists():
        hint = " (run fastsdcpu/src/upscale_openers.py)" if PRINT_ART else ""
        raise SystemExit(f"book.yaml: opener for unit {n} not found: {path}{hint}")
    return f'<figure class="opener-art"><img src="../art/openers/{e(rel)}" alt=""></figure>'


def unit_html(unit: Unit, texts: TextsFile, meta: Any, appendix: list[str]) -> str:
    n = unit.unit
    answers: list[tuple[str, str]] = []
    numbers = book_order(texts)
    main = [t for t in texts.texts if t.section == "texts"]
    extra = [t for t in texts.texts if t.section == "extra"]
    is_extra = is_extra_exercise

    def ex(x: Exercise) -> str:
        return render_exercise(x, numbers[x.id], n, answers)

    goals = "".join(f"<li>{icon('check')}{e(g)}</li>" for g in meta.can_do_uz)
    figure = FIGURES[n]() if n in FIGURES else ""
    art = opener_art(n)
    out = [f'<div class="unit" data-unit="{n}">',
           f'<span class="run-unit">{n}-dars · {e(meta.title_de)}</span>',
           art,
           '<header class="opener">',
           f'<div class="opener-text"><p class="kicker">{n}-dars · {e(meta.level)}</p>',
           f'<h1 class="de">{e(meta.title_de)}</h1><p class="sub">{e(meta.title_uz)}</p></div>',
           OPENER_DRAW if n == 1 and not art else "",
           "</header>",
           '<div class="opener-grid">',
           f'<div><p class="intro">{e(texts.intro.get("uz", ""))}</p>{figure}</div>',
           (f'<div class="goals"><h4>Bu darsda men …</h4><ul>{goals}</ul>'
            f'<dl><dt>{icon("grammar")}Grammatika</dt><dd>{e(meta.grammar_uz)}</dd>'
            f'<dt>{icon("speak")}telc</dt><dd>{e(meta.telc)}</dd></dl></div>'),
           "</div>"]

    body: list[str] = []
    for i, t in enumerate(main, 1):
        body.append(render_text(t, f"{n}.{i}"))
        body += [ex(x) for x in texts.exercises
                 if x.text == t.id and x.section != "telc" and not is_extra(x)]
    out.append(section("A", "Matnlar", "texts", body))

    body = [render_grammar(g) for g in texts.grammar]
    body += [ex(x) for x in texts.exercises if not x.text and x.section == "texts"]
    out.append(section("B", "Grammatika", "grammar", body))

    out.append(section("C", "telc mashqlari", "telc",
                       [ex(x) for x in texts.exercises if x.section == "telc"], "telc-sec"))

    body = [render_text(t, f"{n}.{i}") for i, t in enumerate(extra, len(main) + 1)]
    body += [ex(x) for x in texts.exercises if is_extra(x) and x.section != "telc"]
    out.append(section("D", "Qoʻshimcha: mustaqil ish uchun", "extra", body))

    checks = "".join(f"<li>{icon('check')}Men {e(g[0].lower() + g[1:])}</li>" for g in meta.can_do_uz)
    out.append(section("E", "Soʻzlar", "words", [
        f'<div class="words-app">{qr(f"u{n:02d}-words", "Ilovada")}'
        f'<p><b>Soʻzlarni ilovada takrorlang.</b> QR kodni telefon kamerasi bilan skanerlang: '
        f'shu darsning soʻzlari kartochkalar va mashqlar bilan ochiladi.</p></div>',
        f'<h3 class="wl-head">{icon("vocab")}Asosiy soʻzlar <small>yod oling · {len(unit.core)}</small></h3>',
        f'<table class="wl"><tbody>{word_rows(unit.core)}</tbody></table>',
        f'<h3 class="wl-head">{icon("vocab")}Qoʻshimcha soʻzlar <small>{len(unit.extra)}</small></h3>',
        f'<table class="wl extra"><tbody>{word_rows(unit.extra)}</tbody></table>',
        f'<section class="selfcheck"><h3>{icon("check")}Oʻzingizni tekshiring</h3><ul>{checks}</ul></section>',
    ]))
    out.append('<div class="unit-end"></div></div>')

    # appendix
    ap = ['<div class="appendix">',
          section_head("", f"Ilova · {n}-dars", "key"),
          f'<div class="cols"><h3>{icon("read")}Matnlar tarjimasi</h3>']
    for i, t in enumerate(main + extra, 1):
        lines = "".join(
            f"<p>{'<b>' + e(x.speaker) + ':</b> ' if x.speaker else ''}{e(x.uz)}</p>" for x in t.lines + t.body
        )
        ap.append(f'<div class="tr"><h4>{n}.{i} {e(t.title_uz)}</h4>{lines}</div>')
    ap.append(f'<h3>{icon("key")}Javoblar</h3><dl class="answers">')
    ap += [f"<dt>{e(label)}</dt><dd class='de'>{e(key)}</dd>" for label, key in answers]
    ap.append("</dl></div></div>")
    appendix.append("".join(ap))
    return "".join(out)


# Runs inside Paged.js on every laid-out page:
# - a tab with the unit number on the outer edge; it steps down the page from unit to
#   unit, so on a closed book each unit has its own spot;
# - a lined "Yozuvlar" (notes) area that fills the rest of a unit's last page and any
#   blank left-hand page before the next unit, so no page is left half empty.
TABS_JS = """
const NOTES_MIN = 90;  // px; below this the space is too small to be worth lines
function notes(height) {
  const box = document.createElement('div');
  box.className = 'notes';
  const mm = 96 / 25.4, rows = Math.floor((height - 9 * mm) / (7 * mm));
  box.innerHTML = '<h3>Yozuvlar</h3>' + '<span class="nl"></span>'.repeat(Math.max(rows, 0));
  return box;
}
class EdgeTabs extends Paged.Handler {
  constructor(chunker, polisher, caller) { super(chunker, polisher, caller); this.unit = null; }
  afterPageLayout(page) {
    const u = page.querySelector('[data-unit]');
    if (u) this.unit = u.getAttribute('data-unit');
    if (page.querySelector('.appendix')) this.unit = null;
    if (!this.unit) return;
    const content = page.querySelector('.pagedjs_page_content');
    const end = page.querySelector('.unit-end');
    if (page.classList.contains('pagedjs_blank_page')) {
      content.appendChild(notes(content.getBoundingClientRect().height - 4));
    } else if (end) {
      const left = content.getBoundingClientRect().bottom - end.getBoundingClientRect().bottom - 16;
      if (left > NOTES_MIN) end.after(notes(left));
    }
    const n = parseInt(this.unit, 10);
    const tab = document.createElement('div');
    tab.className = 'edge-tab';
    tab.textContent = n;
    tab.style.top = `calc(var(--pagedjs-bleed-top, 0mm) + 24mm + ${(n - 1) % 15} * 16.5mm)`;
    page.querySelector('.pagedjs_sheet').appendChild(tab);
  }
}
Paged.registerHandlers(EdgeTabs);
"""


def build_units(first: int, last: int, html_only: bool = False, for_print: bool = False) -> Path:
    global PRINT_ART
    PRINT_ART = for_print
    syllabus, units = load()
    by_id = {u.id: u for u in syllabus.units}
    BUILD.mkdir(exist_ok=True)
    stem = BUILD / f"kitob_{first:02d}-{last:02d}{'_bosmaxona' if for_print else ''}"
    appendix: list[str] = []
    body = []
    for unit in units:
        if first <= unit.unit <= last:
            texts = load_texts(unit.unit)
            assert texts, f"unit {unit.unit} has no texts"
            body.append(unit_html(unit, texts, by_id[unit.unit], appendix))
    tabs_js = TABS_JS
    level = "–".join(sorted({by_id[u].level for u in range(first, last + 1)}))
    css = (Path(__file__).parent / "book.css").read_text(encoding="utf-8")
    css = css.replace("BOOK_TITLE", f"Nemis tili {level}")
    if for_print:  # 3 mm bleed on every side and crop marks for the print shop
        css += "\n@page { bleed: 3mm; marks: crop; }\n"
    html = f"""<!doctype html>
<html lang="uz"><head><meta charset="utf-8">
<title>Nemis tili {level} · {first}–{last}-darslar</title>
<style>{css}</style>
<script>window.PagedConfig = {{ after: () => {{ window.__pagedDone = true; }} }};</script>
<script src="../assets/vendor/paged.polyfill.js"></script>
<script>{tabs_js}</script>
</head><body>{"".join(body)}{"".join(appendix)}</body></html>"""
    out = stem.with_suffix(".html")
    out.write_text(html, encoding="utf-8")
    if html_only:
        return out
    chrome = next((c for c in CHROME if c.exists()), None)
    if not chrome:
        raise SystemExit("Chrome or Edge not found; open the .html in Chrome and print to PDF.")
    pdf = stem.with_suffix(".pdf")
    script = Path(__file__).parent / "print_pdf.mjs"
    subprocess.run(["node", str(script), str(chrome), str(out), str(pdf)], check=True)
    return pdf


def main(argv: list[str]) -> int:
    html_only = "--html-only" in argv
    args = [a for a in argv if not a.startswith("--")]
    if len(args) == 3 and args[0] == "units":
        print(f"wrote {build_units(int(args[1]), int(args[2]), html_only, '--print' in argv)}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
