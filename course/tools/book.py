"""Build print PDFs from the course data.

python course/tools/book.py units 1 2     # book pages for units 1–2  -> course/build/
python course/tools/book.py vocab 1 15    # vocabulary bank, units 1–15 -> course/build/
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    BaseDocTemplate,
    CondPageBreak,
    Flowable,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

sys.path.insert(0, str(Path(__file__).parent))
from course import COURSE, Exercise, Item, Text, TextsFile, Unit, headword, load, load_texts

BUILD = COURSE / "build"
FONTS = Path("C:/Windows/Fonts")
FONT = "Book"

INK = colors.HexColor("#1d2733")
MUTED = colors.HexColor("#5b6672")
PRIMARY = colors.HexColor("#1f6f8b")
PRIMARY_LIGHT = colors.HexColor("#e6f1f5")
TELC = colors.HexColor("#d9731a")
TELC_LIGHT = colors.HexColor("#fdf0e4")
GLOSS = colors.HexColor("#fff8e1")
RULE = colors.HexColor("#c9d3dc")

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm
WIDTH = PAGE_W - 2 * MARGIN


def register_fonts() -> None:
    files = {"": "segoeui", "-Bold": "segoeuib", "-Italic": "segoeuii", "-BoldItalic": "segoeuiz"}
    for suffix, name in files.items():
        pdfmetrics.registerFont(TTFont(FONT + suffix, str(FONTS / f"{name}.ttf")))
    pdfmetrics.registerFontFamily(
        FONT,
        normal=FONT,
        bold=FONT + "-Bold",
        italic=FONT + "-Italic",
        boldItalic=FONT + "-BoldItalic",
    )


def style(name: str, **kw: Any) -> ParagraphStyle:
    base: dict[str, Any] = {"fontName": FONT, "fontSize": 10, "leading": 14, "textColor": INK}
    base.update(kw)
    return ParagraphStyle(name, **base)


S = {
    "body": style("body"),
    "small": style("small", fontSize=8.5, leading=11.5),
    "muted": style("muted", fontSize=9, leading=12, textColor=MUTED),
    "situation": style("situation", fontName=FONT + "-Italic", textColor=MUTED, spaceAfter=4),
    "h1": style("h1", fontName=FONT + "-Bold", fontSize=26, leading=30, textColor=PRIMARY),
    "h1sub": style("h1sub", fontSize=15, leading=19, textColor=MUTED, spaceAfter=10),
    "h2": style(
        "h2",
        fontName=FONT + "-Bold",
        fontSize=15,
        leading=19,
        textColor=PRIMARY,
        spaceBefore=10,
        spaceAfter=6,
    ),
    "h3": style("h3", fontName=FONT + "-Bold", fontSize=12, leading=15, spaceBefore=8),
    "h3sub": style("h3sub", fontSize=9.5, leading=12, textColor=MUTED, spaceAfter=3),
    "dialog": style("dialog", fontSize=10.5, leading=14.5),
    "speaker": style(
        "speaker", fontName=FONT + "-Bold", fontSize=10.5, leading=14.5, textColor=PRIMARY
    ),
    "cell": style("cell", fontSize=9, leading=11.5),
    "cellb": style("cellb", fontName=FONT + "-Bold", fontSize=9, leading=11.5),
    "cellhead": style(
        "cellhead", fontName=FONT + "-Bold", fontSize=9, leading=11.5, textColor=colors.white
    ),
    "cover": style(
        "cover",
        fontName=FONT + "-Bold",
        fontSize=30,
        leading=36,
        textColor=PRIMARY,
        alignment=TA_CENTER,
    ),
    "coversub": style("coversub", fontSize=14, leading=20, textColor=MUTED, alignment=TA_CENTER),
}


def p(text: str, st: str = "body") -> Paragraph:
    return Paragraph(text, S[st])


def esc(text: object) -> str:
    return escape(str(text))


# --------------------------------------------------------------------------- page frame


FRAME_H = PAGE_H - 38 * mm


class SetHeader(Flowable):  # type: ignore[misc]
    """Zero-size marker: changes the running header from this point on.

    The header shows what the page *starts* with, so a marker only changes the
    current page's header when it sits at the very top of the page.
    """

    def __init__(self, state: dict[str, str], text: str) -> None:
        super().__init__()
        self.state, self.text = state, text
        self.at_top = False

    def wrap(self, _w: float, avail_h: float) -> tuple[float, float]:
        self.at_top = avail_h >= FRAME_H - 20
        return 0, 0

    def draw(self) -> None:
        self.state["current"] = self.text
        if self.at_top:
            self.state["page"] = self.text


def make_doc(path: Path, title: str, state: dict[str, str]) -> BaseDocTemplate:
    def start(_canv: Canvas, _doc: BaseDocTemplate) -> None:
        state["page"] = state.get("current", "")

    def decorate(canv: Canvas, doc: BaseDocTemplate) -> None:
        canv.saveState()
        canv.setFont(FONT, 8.5)
        canv.setFillColor(MUTED)
        if state.get("page"):
            canv.drawString(MARGIN, PAGE_H - 12 * mm, state["page"])
            canv.setStrokeColor(RULE)
            canv.line(MARGIN, PAGE_H - 13.5 * mm, PAGE_W - MARGIN, PAGE_H - 13.5 * mm)
        canv.drawRightString(PAGE_W - MARGIN, 10 * mm, str(doc.page))
        canv.drawString(MARGIN, 10 * mm, title)
        canv.restoreState()

    doc = BaseDocTemplate(
        str(path),
        pagesize=A4,
        title=title,
        author="Nemis tili A1–A2 kursi",
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=20 * mm,
        bottomMargin=18 * mm,
    )
    frame = Frame(MARGIN, 18 * mm, WIDTH, FRAME_H, id="main")
    doc.addPageTemplates(
        [PageTemplate(id="page", frames=[frame], onPage=start, onPageEnd=decorate)]
    )
    return doc


def boxed(flowables: list[Flowable], fill: colors.Color, border: colors.Color) -> Table:
    t = Table([[flowables]], colWidths=[WIDTH])
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), fill),
                ("BOX", (0, 0), (-1, -1), 0.6, border),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return t


def grid(
    rows: list[list[Any]], widths: list[float], header: bool = True, zebra: bool = False
) -> Table:
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    cmds: list[tuple[Any, ...]] = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if header:
        cmds.append(("BACKGROUND", (0, 0), (-1, 0), PRIMARY))
    if zebra:
        for r in range(1 if header else 0, len(rows)):
            if r % 2 == 0:
                cmds.append(("BACKGROUND", (0, r), (-1, r), colors.HexColor("#f5f8fa")))
    t.setStyle(TableStyle(cmds))
    return t


# --------------------------------------------------------------------------- unit pages


def render_text(t: Text, number: str) -> list[Flowable]:
    out: list[Flowable] = [
        CondPageBreak(60 * mm),
        p(f"{number} · {esc(t.title_de)}", "h3"),
        p(f"{esc(t.title_uz)}  ·  ► Audio {number}", "h3sub"),
        p(esc(t.situation_uz), "situation"),
    ]
    if t.form:
        rows = [[p(f"<b>{esc(t.form.title)}</b>", "cell"), ""]]
        rows += [[p(esc(f.label), "cellb"), p(esc(f.value), "cell")] for f in t.form.fields]
        form = Table(rows, colWidths=[55 * mm, 75 * mm])
        form.setStyle(
            TableStyle(
                [
                    ("SPAN", (0, 0), (-1, 0)),
                    ("BOX", (0, 0), (-1, -1), 0.8, PRIMARY),
                    ("LINEBELOW", (0, 0), (-1, -2), 0.3, RULE),
                    ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_LIGHT),
                ]
            )
        )
        out += [form, Spacer(1, 6)]
    if t.lines:
        rows = [[p(esc(x.speaker or ""), "speaker"), p(esc(x.de), "dialog")] for x in t.lines]
        table = Table(rows, colWidths=[32 * mm, WIDTH - 32 * mm])
        table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 1.5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
                ]
            )
        )
        out.append(table)
    for x in t.body:
        out.append(
            Paragraph(
                esc(x.de),
                S["dialog"],
            )
        )
        out.append(Spacer(1, 3))
    if t.glossary:
        half = (len(t.glossary) + 1) // 2
        cols = [t.glossary[:half], t.glossary[half:]]
        rows = []
        for i in range(half):
            row = []
            for col in cols:
                g = col[i] if i < len(col) else None
                row.append(p(f"<b>{esc(g.de)}</b> – {esc(g.uz)}", "cell") if g else "")
            rows.append(row)
        gl = Table(rows, colWidths=[(WIDTH - 16) / 2] * 2)
        gl.setStyle(
            TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)])
        )
        out += [
            Spacer(1, 6),
            boxed([p("<b>Lugʻat</b>", "small"), gl], GLOSS, colors.HexColor("#e8d48a")),
        ]
    out.append(Spacer(1, 8))
    return out


def letters(n: int) -> list[str]:
    return [chr(ord("a") + i) for i in range(n)]


def match_layout(pairs: list[dict[str, str]]) -> tuple[list[str], list[str], list[str]]:
    """Left items in order, right items alphabetised; returns key letters per left item."""
    right = sorted({pr["right"] for pr in pairs}, key=str.casefold)
    tags = letters(len(right))
    key = [tags[right.index(pr["right"])] for pr in pairs]
    return (
        [pr["left"] for pr in pairs],
        [f"{t}) {r}" for t, r in zip(tags, right, strict=True)],
        key,
    )


BLANK = "________"


def render_exercise(x: Exercise, n: int, answers: list[tuple[str, str]]) -> list[Flowable]:
    data = x.model_extra or {}
    badge = ' <font color="#d9731a"><b>telc</b></font>' if x.section == "telc" else ""
    head = p(
        f'<font color="#1f6f8b"><b>{n}-mashq</b></font>{badge}  {esc(x.instruction_uz)}', "body"
    )
    body: list[Flowable] = []
    key = ""
    items = data.get("items", [])
    hearing = "Hören" in x.instruction_uz

    if "source_de" in data and not hearing:
        body.append(boxed([p(esc(data["source_de"]), "body")], PRIMARY_LIGHT, RULE))
        body.append(Spacer(1, 4))
    if hearing:
        body.append(p(f"► Audio: {n}-mashq (matni ilovada)", "muted"))
    if x.type == "true_false":
        rows = [[p("", "cell"), p("<b>R</b>", "cell"), p("<b>F</b>", "cell")]]
        rows += [[p(f"{i}. {esc(it['de'])}", "cell"), "□", "□"] for i, it in enumerate(items, 1)]
        t = Table(rows, colWidths=[WIDTH - 24 * mm, 12 * mm, 12 * mm])
        t.setStyle(
            TableStyle(
                [
                    ("ALIGN", (1, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, -1), FONT),
                    ("FONTSIZE", (1, 1), (-1, -1), 13),
                    ("LINEBELOW", (0, 0), (-1, -1), 0.3, RULE),
                ]
            )
        )
        body.append(t)
        key = ", ".join(f"{i} {'R' if it['answer'] else 'F'}" for i, it in enumerate(items, 1))
    elif x.type == "match":
        left, right, k = match_layout(data["pairs"])
        rows = []
        for i in range(max(len(left), len(right))):
            rows.append(
                [
                    p(f"{i + 1}. {esc(left[i])}" if i < len(left) else "", "cell"),
                    p("___", "cell") if i < len(left) else "",
                    p(esc(right[i]) if i < len(right) else "", "cell"),
                ]
            )
        t = Table(rows, colWidths=[WIDTH * 0.5, 12 * mm, WIDTH * 0.5 - 12 * mm])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
        body.append(t)
        key = ", ".join(f"{i} {c}" for i, c in enumerate(k, 1))
    elif x.type == "sort":
        groups: dict[str, list[str]] = data["groups"]
        words = sorted((w for ws in groups.values() for w in ws), key=str.casefold)
        body.append(boxed([p(" · ".join(esc(w) for w in words), "body")], PRIMARY_LIGHT, RULE))
        width = WIDTH / len(groups)
        rows = [[p(f"<b>{esc(g)}</b>", "cell") for g in groups]]
        rows += [["" for _ in groups] for _ in range(max(len(v) for v in groups.values()))]
        t = Table(rows, colWidths=[width] * len(groups), rowHeights=[None] + [16] * (len(rows) - 1))
        t.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.4, RULE),
                    ("BACKGROUND", (0, 0), (-1, 0), PRIMARY_LIGHT),
                ]
            )
        )
        body += [Spacer(1, 4), t]
        key = "; ".join(f"{g}: {', '.join(v)}" for g, v in groups.items())
    elif x.type in ("gap", "choice"):
        for i, it in enumerate(items, 1):
            line = esc(it["de"]).replace("___", BLANK)
            if x.type == "choice":
                opts = "   ".join(
                    f"{t}) {esc(o)}"
                    for t, o in zip(letters(len(it["options"])), it["options"], strict=True)
                )
                line += f'<br/><font color="#5b6672">{opts}</font>'
            body.append(p(f"{i}. {line}", "body"))
        key = "; ".join(f"{i} {it['answer']}" for i, it in enumerate(items, 1))
    elif x.type == "order":
        for i, it in enumerate(items, 1):
            body.append(p(f"{i}. " + "  /  ".join(esc(w) for w in it["words"]), "body"))
            body.append(p('<font color="#c9d3dc">' + "_" * 70 + "</font>", "body"))
        key = "; ".join(f"{i} {it['answer']}" for i, it in enumerate(items, 1))
    elif x.type == "form":
        rows = []
        for f in data["fields"]:
            value = esc(f["value"]) if f.get("given") else ""
            rows.append([p(esc(f["label"]), "cellb"), p(value, "cell")])
        t = Table(rows, colWidths=[55 * mm, 80 * mm], rowHeights=[18] * len(rows))
        t.setStyle(
            TableStyle(
                [
                    ("GRID", (0, 0), (-1, -1), 0.5, RULE),
                    ("BACKGROUND", (0, 0), (0, -1), PRIMARY_LIGHT),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ]
            )
        )
        body.append(t)
        key = "; ".join(f"{f['label']}: {f['value']}" for f in data["fields"] if not f.get("given"))
    elif x.type in ("speak", "write"):
        cues = data.get("cues", [])
        if cues:
            cards = Table(
                [[p(f"<b>{esc(c)}</b>", "body") for c in cues]],
                colWidths=[min(40 * mm, WIDTH / len(cues))] * len(cues),
            )
            cards.setStyle(
                TableStyle(
                    [
                        ("BOX", (0, 0), (-1, -1), 0.6, TELC if x.section == "telc" else PRIMARY),
                        (
                            "INNERGRID",
                            (0, 0),
                            (-1, -1),
                            0.6,
                            TELC if x.section == "telc" else PRIMARY,
                        ),
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, -1),
                            TELC_LIGHT if x.section == "telc" else PRIMARY_LIGHT,
                        ),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ]
                )
            )
            cards.hAlign = "LEFT"
            body.append(cards)
        if x.type == "write":
            for _ in range(5):
                body.append(p('<font color="#c9d3dc">' + "_" * 78 + "</font>", "body"))
        key = f"Namuna: {data['model_de']}"
    if "glossary" in data:
        gloss = "; ".join(f"<b>{esc(g['de'])}</b> – {esc(g['uz'])}" for g in data["glossary"])
        body.append(p(f"Lugʻat: {gloss}", "small"))
    answers.append((f"{n}-mashq", key))
    if hearing and "source_de" in data:
        answers.append((f"{n}-mashq (audio matni)", data["source_de"]))
    return [KeepTogether([Spacer(1, 4), head, Spacer(1, 3), *body[:2]]), *body[2:], Spacer(1, 8)]


def section(title: str, color: colors.Color = PRIMARY) -> list[Flowable]:
    bar = Table([[p(f'<font color="white"><b>{esc(title)}</b></font>', "body")]], colWidths=[WIDTH])
    bar.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), color),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return [CondPageBreak(50 * mm), Spacer(1, 8), bar, Spacer(1, 6)]


def word_list(items: list[Item]) -> Table:
    rows = [[p("Nemischa", "cellhead"), p("Oʻzbekcha", "cellhead")]]
    rows += [[p(esc(headword(i)), "cellb"), p(esc(i.uz), "cell")] for i in items]
    return grid(rows, [WIDTH * 0.55, WIDTH * 0.45], zebra=True)


def unit_story(
    unit: Unit, texts: TextsFile, meta: Any, state: dict[str, str], appendix: list[Flowable]
) -> list[Flowable]:
    n = unit.unit
    header = f"{n}-dars · {meta.title_de} · {meta.title_uz}"
    story: list[Flowable] = [SetHeader(state, header)]
    goals = "".join(f"□  {esc(g)}<br/>" for g in meta.can_do_uz)
    opener = boxed(
        [
            p(f"<b>Bu darsda:</b><br/>{goals}", "body"),
            Spacer(1, 4),
            p(f"<b>Grammatika:</b> {esc(meta.grammar_uz)}", "body"),
            p(f"<b>telc:</b> {esc(meta.telc)}", "body"),
        ],
        PRIMARY_LIGHT,
        PRIMARY,
    )
    story += [
        p(f"{n}-DARS · {meta.level}", "muted"),
        p(esc(meta.title_de), "h1"),
        p(esc(meta.title_uz), "h1sub"),
        opener,
        Spacer(1, 10),
        p(esc(texts.intro.get("uz", "")), "body"),
    ]

    answers: list[tuple[str, str]] = []
    counter = iter(range(1, 100))
    main = [t for t in texts.texts if t.section == "texts"]
    extra = [t for t in texts.texts if t.section == "extra"]

    def is_extra(x: Exercise) -> bool:
        return x.section == "extra" or (x.text or "").endswith(("t4", "t5"))

    story += section("A · Matnlar")
    for i, t in enumerate(main, 1):
        story += render_text(t, f"{n}.{i}")
        for x in texts.exercises:
            if x.text == t.id and x.section != "telc" and not is_extra(x):
                story += render_exercise(x, next(counter), answers)

    story += section("B · Grammatika")
    for g in texts.grammar:
        header_row = [p(esc(h), "cellhead") for h in g.table["header"]]
        rows = [header_row] + [[p(esc(c), "cell") for c in r] for r in g.table["rows"]]
        cols = len(header_row)
        story.append(
            KeepTogether(
                [
                    p(esc(g.title_uz), "h3"),
                    p(esc(g.explanation_uz), "body"),
                    Spacer(1, 5),
                    grid(rows, [WIDTH / cols] * cols),
                    Spacer(1, 8),
                ]
            )
        )
    for x in texts.exercises:
        if not x.text and x.section == "texts":
            story += render_exercise(x, next(counter), answers)

    story += section("C · telc mashqlari", TELC)
    for x in texts.exercises:
        if x.section == "telc":
            story += render_exercise(x, next(counter), answers)

    story += section("D · Qoʻshimcha: mustaqil ish uchun")
    for i, t in enumerate(extra, len(main) + 1):
        story += render_text(t, f"{n}.{i}")
    for x in texts.exercises:
        if is_extra(x) and x.section != "telc":
            story += render_exercise(x, next(counter), answers)

    story += section("E · Soʻzlar")
    story += [
        p("<b>Asosiy soʻzlar</b> – yod oling!", "body"),
        Spacer(1, 4),
        word_list(unit.core),
        Spacer(1, 8),
        p("<b>Qoʻshimcha soʻzlar</b>", "body"),
        Spacer(1, 4),
        word_list(unit.extra),
        Spacer(1, 10),
    ]
    checks = "".join(f"□  Men {esc(g[0].lower() + g[1:])}<br/>" for g in meta.can_do_uz)
    story.append(KeepTogether([p("Oʻzingizni tekshiring", "h3"), p(checks, "body")]))

    # appendix: translations + answer key
    appendix += [
        SetHeader(state, f"Ilova · {n}-dars"),
        p(f"{n}-dars · {esc(meta.title_de)}", "h2"),
        p("Matnlar tarjimasi", "h3"),
    ]
    for i, t in enumerate(main + extra, 1):
        appendix.append(p(f"<b>{n}.{i} {esc(t.title_uz)}</b>", "body"))
        for line in t.lines + t.body:
            who = f"<b>{esc(line.speaker)}:</b> " if line.speaker else ""
            appendix.append(p(who + esc(line.uz), "small"))
        appendix.append(Spacer(1, 4))
    appendix.append(p("Javoblar", "h3"))
    for label, key in answers:
        appendix.append(p(f"<b>{esc(label)}:</b> {esc(key)}", "small"))
    appendix.append(PageBreak())
    return story


def build_units(first: int, last: int) -> Path:
    syllabus, units = load()
    by_id = {u.id: u for u in syllabus.units}
    BUILD.mkdir(exist_ok=True)
    path = BUILD / f"kitob_{first:02d}-{last:02d}-darslar.pdf"
    state: dict[str, str] = {}
    title = "Nemis tili A1 – darslik (namuna)"
    doc = make_doc(path, title, state)
    story: list[Flowable] = [
        Spacer(1, 70 * mm),
        p("Deutsch A1", "cover"),
        Spacer(1, 6),
        p("Nemis tili – oʻzbek tilida soʻzlashuvchilar uchun", "coversub"),
        Spacer(1, 4),
        p(f"{first}–{last}-darslar · namuna sahifalar", "coversub"),
        Spacer(1, 30 * mm),
        p("telc Start Deutsch 1 imtihoniga tayyorlov", "coversub"),
        PageBreak(),
    ]
    appendix: list[Flowable] = []
    for unit in units:
        if first <= unit.unit <= last:
            texts = load_texts(unit.unit)
            assert texts, f"unit {unit.unit} has no texts"
            story += unit_story(unit, texts, by_id[unit.unit], state, appendix)
            story.append(PageBreak())
    doc.build(story + appendix)
    return path


# --------------------------------------------------------------------------- vocabulary


def build_vocab(first: int, last: int) -> Path:
    syllabus, units = load()
    by_id = {u.id: u for u in syllabus.units}
    BUILD.mkdir(exist_ok=True)
    path = BUILD / f"lugat_banki_{first:02d}-{last:02d}-darslar.pdf"
    state: dict[str, str] = {}
    chosen = [u for u in units if first <= u.unit <= last]
    total = sum(len(u.core) + len(u.extra) for u in chosen)
    levels = sorted({by_id[u.unit].level for u in chosen})
    level = "–".join(levels)
    doc = make_doc(path, f"Lugʻat banki · {first}–{last}-darslar", state)
    story: list[Flowable] = [
        Spacer(1, 60 * mm),
        p("Lugʻat banki", "cover"),
        Spacer(1, 6),
        p(f"Nemis tili {level} · {first}–{last}-darslar", "coversub"),
        Spacer(1, 4),
        p(f"{total} ta soʻz va ibora, har biri misol bilan", "coversub"),
        Spacer(1, 25 * mm),
    ]
    contents = [[p("Dars", "cellhead"), p("Mavzu", "cellhead"), p("Soʻzlar", "cellhead")]]
    for u in chosen:
        m = by_id[u.unit]
        contents.append(
            [
                p(str(u.unit), "cell"),
                p(f"{esc(m.title_de)} – {esc(m.title_uz)}", "cell"),
                p(f"{len(u.core)} + {len(u.extra)}", "cell"),
            ]
        )
    story += [
        grid(contents, [16 * mm, WIDTH - 46 * mm, 30 * mm], zebra=True),
        Spacer(1, 6),
        p("Soʻzlar: asosiy + qoʻshimcha. Qoʻshimcha soʻzlar ● belgisi bilan.", "muted"),
        PageBreak(),
    ]
    widths = [10 * mm, 52 * mm, 44 * mm, WIDTH - 106 * mm]
    for u in chosen:
        m = by_id[u.unit]
        story += [
            CondPageBreak(40 * mm),
            SetHeader(state, f"Lugʻat banki · {u.unit}-dars · {m.title_de}"),
            p(f"{u.unit}-dars · {esc(m.title_de)}", "h2"),
            p(esc(m.title_uz), "h3sub"),
        ]
        rows = [
            [
                p("№", "cellhead"),
                p("Nemischa", "cellhead"),
                p("Oʻzbekcha", "cellhead"),
                p("Misol", "cellhead"),
            ]
        ]
        for tier, items in (("", u.core), ("● ", u.extra)):
            for i, item in enumerate(items, 1):
                rows.append(
                    [
                        p(f"{tier}{i}", "cell"),
                        p(esc(headword(item)), "cellb"),
                        p(esc(item.uz), "cell"),
                        p(
                            f"{esc(item.ex_de)}<br/>"
                            f"<font color='#5b6672'><i>{esc(item.ex_uz)}</i></font>",
                            "cell",
                        ),
                    ]
                )
        table = grid(rows, widths, zebra=True)
        extra_start = len(u.core) + 1
        table.setStyle(TableStyle([("LINEABOVE", (0, extra_start), (-1, extra_start), 1.2, TELC)]))
        story += [table, Spacer(1, 10)]
    doc.build(story)
    return path


def main(argv: list[str]) -> int:
    register_fonts()
    if len(argv) == 3 and argv[0] in ("units", "vocab"):
        first, last = int(argv[1]), int(argv[2])
        path = build_units(first, last) if argv[0] == "units" else build_vocab(first, last)
        print(f"wrote {path}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
