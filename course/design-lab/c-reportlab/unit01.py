"""Variant C — ReportLab (the engine book.py already uses), drawn on a canvas.

Fonts: Candara = titles + German · Corbel = Uzbek/UI · Ink Free = hand notes · Consolas = letters.
Run:  backend\\.venv\\Scripts\\python course\\design-lab\\c-reportlab\\unit01.py
"""

import math
from pathlib import Path

from reportlab.graphics import renderPDF
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

OUT = Path(__file__).with_suffix(".pdf")
F = Path("C:/Windows/Fonts")
for name, file in [("Cand", "Candara"), ("Cand-B", "Candarab"), ("Cand-I", "Candarai"),
                   ("Corb", "corbel"), ("Corb-B", "corbelb"), ("Corb-I", "corbeli"),
                   ("Hand", "Inkfree"), ("Mono", "consola"), ("Mono-B", "consolab")]:
    pdfmetrics.registerFont(TTFont(name, str(F / f"{file}.ttf")))
pdfmetrics.registerFontFamily("Corb", normal="Corb", bold="Corb-B", italic="Corb-I", boldItalic="Corb-B")
pdfmetrics.registerFontFamily("Cand", normal="Cand", bold="Cand-B", italic="Cand-I", boldItalic="Cand-B")

INK = HexColor("#22223b")
MUTED = HexColor("#6b6b80")
GREEN = HexColor("#2d6a4f")
GREEN_L = HexColor("#d8f3dc")
TOMATO = HexColor("#e85d3f")
TOMATO_L = HexColor("#fde2db")
SKY = HexColor("#4ea8de")
SKY_L = HexColor("#dcefff")
SUN = HexColor("#ffc93c")
DUSK = HexColor("#9d4edd")
NIGHT = HexColor("#283c6b")
GRID = HexColor("#e7ecef")

W, H = A4
M = 34  # margin

body = ParagraphStyle("b", fontName="Corb", fontSize=10, leading=13.5, textColor=INK)


def para(c, html, x, ytop, w, style=body):
    p = Paragraph(html, style)
    _, h = p.wrap(w, 1000)
    p.drawOn(c, x, ytop - h)
    return h


def label(c, x, y, txt, font="Corb", size=9, color=INK, anchor="l"):
    c.setFont(font, size)
    c.setFillColor(color)
    {"l": c.drawString, "c": c.drawCentredString, "r": c.drawRightString}[anchor](x, y, txt)


def heading(c, x, y, title, sub):
    label(c, x, y, title, "Cand-B", 14, GREEN)
    tw = pdfmetrics.stringWidth(title, "Cand-B", 14)
    label(c, x + tw + 6, y + 1, sub, "Corb", 8.5, MUTED)
    c.setStrokeColor(SUN)
    c.setLineWidth(3)
    c.line(x, y - 4, x + min(tw, 40), y - 4)


def notebook(c):
    c.setFillColor(HexColor("#fffdf8"))
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(GRID)
    for gx in range(14, int(W), 14):
        for gy in range(14, int(H), 14):
            c.circle(gx, gy, 0.55, stroke=0, fill=1)


def header(c):
    top = H - M
    c.setFillColor(GREEN)
    c.roundRect(M, top - 112, W - 2 * M, 112, 14, stroke=0, fill=1)
    # big outline number
    c.setFillColor(HexColor("#3f8a68"))
    c.setFont("Cand-B", 150)
    c.drawRightString(W - M - 14, top - 108, "01")
    label(c, M + 20, top - 26, "1-DARS  ·  A1  ·  MAVZUGA KIRISH", "Corb-B", 9, SUN)
    label(c, M + 18, top - 72, "Hallo!", "Cand-B", 50, white)
    label(c, M + 20, top - 96, "Salomlashish va tanishuv", "Corb", 16, HexColor("#d8f3dc"))
    # hand note
    c.saveState()
    c.translate(M + 250, top - 58)
    c.rotate(8)
    label(c, 0, 0, "Wie heißt du?", "Hand", 17, SUN)
    c.restoreState()
    # roadmap pills
    steps = ["Kirish", "Matnlar", "Grammatika", "telc", "Qoʻshimcha", "Takrorlash"]
    x, y = M, top - 134
    pw = (W - 2 * M - 5 * 6) / 6
    for i, s in enumerate(steps):
        on = i == 0
        c.setFillColor(TOMATO if on else white)
        c.setStrokeColor(TOMATO if on else HexColor("#cfd6dc"))
        c.setLineWidth(0.8)
        c.roundRect(x, y, pw, 16, 8, stroke=1, fill=1)
        label(c, x + pw / 2, y + 4.8, f"{i + 1}  {s}", "Corb-B" if on else "Corb", 8.5, white if on else MUTED, "c")
        x += pw + 6
    return y - 14


def intro_and_cando(c, ytop):
    lw = 300
    h = para(c, "Bu darsda nemischa salomlashish, xayrlashish va oʻzingizni tanishtirishni oʻrganasiz. "
                "Nemis tilida rasmiy <font name='Cand-B'>Sie</font> va norasmiy <font name='Cand-B'>du</font> "
                "murojaat bor: notanish va katta yoshdagi odamlarga <font name='Cand-B'>Sie</font>, "
                "doʻstlar va oilaga <font name='Cand-B'>du</font> deyiladi.", M, ytop, lw)
    y = ytop - h - 14
    label(c, M, y, "Men … qila olaman", "Cand-B", 12, GREEN)
    y -= 6
    for icon, txt in [("Hi!", "Salomlasha va xayrlasha olaman"), ("ID", "Oʻzimni tanishtira olaman"),
                      ("A-B", "Ismimni harflab ayta olaman")]:
        y -= 21
        c.setFillColor(SKY_L)
        c.roundRect(M, y - 4, lw, 18, 5, stroke=0, fill=1)
        c.setStrokeColor(GREEN)
        c.setLineWidth(1.1)
        c.roundRect(M + 6, y, 10, 10, 2, stroke=1, fill=0)
        label(c, M + 24, y + 1.5, txt, "Corb", 10)
        label(c, M + lw - 8, y + 1.5, icon, "Mono-B", 8.5, SKY, "r")
    # vocab donut (native ReportLab chart)
    cx = M + lw + 22
    data = [22, 5, 4, 3, 3, 17]
    cols = [GREEN, HexColor("#52b788"), SKY, DUSK, HexColor("#c8a2f0"), SUN]
    names = ["ibora", "ot", "ravish", "feʼl", "olmosh, bogʻl.", "qoʻshimcha"]
    d = Drawing(110, 110)
    p = Pie()
    p.x, p.y, p.width, p.height = 5, 5, 100, 100
    p.data = data
    p.innerRadiusFraction = 0.58
    p.startAngle = 90
    p.simpleLabels = 1
    p.labels = None
    p.slices.strokeColor = white
    p.slices.strokeWidth = 1.5
    for i, col in enumerate(cols):
        p.slices[i].fillColor = col
    p.slices[5].popout = 4
    d.add(p)
    label(c, cx, ytop - 2, "Lugʻat", "Cand-B", 12, GREEN)
    renderPDF.draw(d, c, cx - 4, ytop - 128)
    label(c, cx + 51, ytop - 74, "54", "Cand-B", 22, INK, "c")
    label(c, cx + 51, ytop - 86, "soʻz", "Corb", 8, MUTED, "c")
    ly = ytop - 18
    for n, col, nm in zip(data, cols, names):
        ly -= 15
        c.setFillColor(col)
        c.circle(cx + 120, ly + 3, 4, stroke=0, fill=1)
        label(c, cx + 128, ly, f"{n}", "Corb-B", 9)
        label(c, cx + 142, ly, nm, "Corb", 9, MUTED)
    label(c, cx + 100, ly - 16, "37 asosiy + 17 qoʻshimcha", "Hand", 10, TOMATO)
    return min(y - 12, ytop - 140)


def sun_path(c, ytop):
    heading(c, M, ytop - 14, "Kun davomida", "quyosh yoʻli boʻyicha salomlashish")
    base = ytop - 106
    cx, r = W / 2 - 50, 92
    sq = 0.72
    # sky band
    c.setFillColor(SKY_L)
    c.roundRect(M, base - 30, W - 2 * M, 104, 10, stroke=0, fill=1)
    # horizon + arc
    c.setStrokeColor(HexColor("#9fb8c9"))
    c.setDash(3, 3)
    c.setLineWidth(1)
    c.arc(cx - r, base - r * sq, cx + r, base + r * sq, 0, 180)
    c.setDash()
    c.setStrokeColor(GREEN)
    c.setLineWidth(1.6)
    c.line(M + 10, base, W - M - 10, base)
    marks = [(165, "Guten Morgen!", "Xayrli tong", "05–11", SUN), (90, "Guten Tag!", "Xayrli kun", "11–18", HexColor("#ffb400")),
             (15, "Guten Abend!", "Xayrli kech", "18–22", DUSK)]
    for ang, de, uz, t, col in marks:
        a = math.radians(ang)
        x, y = cx + r * math.cos(a), base + r * math.sin(a) * sq
        c.setFillColor(col)
        c.circle(x, y, 9, stroke=0, fill=1)
        c.setStrokeColor(col)
        c.setLineWidth(1.4)
        for k in range(8):
            b = k * math.pi / 4
            c.line(x + 12 * math.cos(b), y + 12 * math.sin(b), x + 15 * math.cos(b), y + 15 * math.sin(b))
        tw = pdfmetrics.stringWidth(de, "Cand-B", 12)
        lx, ly = (x - tw - 20, y + 4) if ang > 120 else (x + 20, y - 4)
        label(c, lx, ly + 2, de, "Cand-B", 12, INK)
        label(c, lx, ly - 9, f"{uz}  ·  {t}", "Corb", 8.5, MUTED)
    # night: moon + stars at right
    mx, my = W - M - 70, base + 42
    c.setFillColor(NIGHT)
    c.roundRect(mx - 34, base - 24, 100, 92, 10, stroke=0, fill=1)
    c.setFillColor(HexColor("#f4f1de"))
    c.circle(mx + 16, my + 4, 12, stroke=0, fill=1)
    c.setFillColor(NIGHT)
    c.circle(mx + 22, my + 8, 11, stroke=0, fill=1)
    for sx, sy in [(-18, 12), (-6, 24), (38, 18), (-24, -6)]:
        c.setFillColor(white)
        c.circle(mx + sx, my + sy, 1.2, stroke=0, fill=1)
    label(c, mx + 16, base + 6, "Gute Nacht!", "Cand-B", 12, white, "c")
    label(c, mx + 16, base - 6, "Xayrli tun · 22+", "Corb", 8.5, HexColor("#c9d3ee"), "c")
    label(c, mx + 16, base - 17, "uxlashdan oldin", "Corb", 8, HexColor("#c9d3ee"), "c")
    # informal note
    label(c, M + 14, base - 20, "Hallo! … Tschüs! — istalgan vaqtda, norasmiy", "Hand", 12, TOMATO)
    return base - 40


def node(c, x, y, initials, name, col, r=15):
    c.setFillColor(col)
    c.circle(x, y, r, stroke=0, fill=1)
    label(c, x, y - 4, initials, "Cand-B", 11, white, "c")
    label(c, x, y - r - 10, name, "Corb", 8.5, INK, "c")


def relation_map(c, x0, ytop, w):
    heading(c, x0, ytop - 14, "Sie yoki du?", "Aziz kimga qanday murojaat qiladi")
    cy = ytop - 92
    cx = x0 + w / 2
    formal = [(x0 + 30, cy + 40, "FW", "Frau Weber"), (x0 + 30, cy - 32, "HB", "Herr Braun")]
    friends = [(x0 + w - 30, cy + 46, "M", "Malika"), (x0 + w - 30, cy + 4, "T", "Tom"), (x0 + w - 30, cy - 38, "A", "Anna")]
    for fx, fy, *_ in formal:
        c.setStrokeColor(NIGHT)
        c.setLineWidth(1.4)
        c.setDash(4, 3)
        c.line(cx, cy, fx, fy)
    for fx, fy, *_ in friends:
        c.setStrokeColor(TOMATO)
        c.setLineWidth(1.8)
        c.setDash()
        c.line(cx, cy, fx, fy)
    c.setDash()
    for fx, fy, ini, nm in formal:
        node(c, fx, fy, ini, nm, NIGHT)
    for fx, fy, ini, nm in friends:
        node(c, fx, fy, ini, nm, TOMATO)
    node(c, cx, cy, "Az", "Aziz", GREEN, r=20)
    # edge labels
    c.setFillColor(white)
    c.roundRect(cx - 74, cy + 22, 52, 15, 7, stroke=0, fill=1)
    label(c, cx - 48, cy + 26.5, "Sie", "Cand-B", 10.5, NIGHT, "c")
    c.setFillColor(white)
    c.roundRect(cx + 22, cy + 22, 52, 15, 7, stroke=0, fill=1)
    label(c, cx + 48, cy + 26.5, "du", "Cand-B", 10.5, TOMATO, "c")
    # phrase pairs under the map
    y = cy - 78
    pairs = [("Guten Tag!", "Hallo!"), ("Wie heißen Sie?", "Wie heißt du?"), ("Wie geht es Ihnen?", "Wie geht's?"),
             ("Auf Wiedersehen!", "Tschüs!")]
    for s, d in pairs:
        c.setFillColor(HexColor("#e4e9f5"))
        c.roundRect(x0, y - 4, w / 2 - 4, 15, 4, stroke=0, fill=1)
        c.setFillColor(TOMATO_L)
        c.roundRect(x0 + w / 2 + 4, y - 4, w / 2 - 4, 15, 4, stroke=0, fill=1)
        label(c, x0 + w / 2 - 10, y, s, "Cand", 10, NIGHT, "r")
        label(c, x0 + w / 2 + 10, y, d, "Cand", 10, HexColor("#b23a1f"))
        y -= 17
    return y


def grammar(c, x0, ytop, w):
    heading(c, x0, ytop - 14, "sein va heißen", "kim + feʼl")
    rows = [("ich", "bin", "e"), ("du", "bist", "t"), ("er/sie/es", "ist", "t"), ("wir", "sind", "en"),
            ("ihr", "seid", "t"), ("sie/Sie", "sind", "en")]
    cw, ch, g = (w - 8) / 2, 30, 8
    for i, (pr, sein, end) in enumerate(rows):
        col, row = i % 2, i // 2
        x = x0 + col * (cw + g)
        y = ytop - 30 - (row + 1) * (ch + 5)
        c.setFillColor(GREEN_L if row % 2 == 0 else HexColor("#fff3c4"))
        c.roundRect(x, y, cw, ch, 6, stroke=0, fill=1)
        label(c, x + 8, y + 18.5, pr, "Corb", 8.5, MUTED)
        label(c, x + 8, y + 6, sein, "Cand-B", 14, DUSK)
        c.setFont("Cand", 12)
        c.setFillColor(INK)
        sx = x + cw - 8 - pdfmetrics.stringWidth("heiß" + end, "Cand", 12)
        c.drawString(sx, y + 7, "heiß")
        c.setFillColor(TOMATO)
        c.setFont("Cand-B", 12)
        c.drawString(sx + pdfmetrics.stringWidth("heiß", "Cand", 12), y + 7, end)
    y = ytop - 30 - 3 * (ch + 5) - 14
    label(c, x0, y, "Men Azizman  →  Ich bin Aziz.", "Hand", 11.5, GREEN)
    # word order
    y -= 24
    heading(c, x0, y, "Soʻroq gapi", "feʼl 2-oʻrinda")
    y -= 24
    x = x0
    for a, v, rest in [("Wie", "heißen", "Sie?"), ("Wer", "ist", "das?")]:
        for i, t in enumerate((a, v, rest)):
            tw = pdfmetrics.stringWidth(t, "Cand-B", 11) + 14
            c.setFillColor(TOMATO if i == 1 else white)
            c.setStrokeColor(TOMATO if i == 1 else HexColor("#cfd6dc"))
            c.roundRect(x, y - 5, tw, 18, 4, stroke=1, fill=1)
            label(c, x + 7, y, t, "Cand-B", 11, white if i == 1 else INK)
            x += tw + 5
        x += 8
    return y


def regions(c, ytop):
    heading(c, M, ytop - 14, "Qayerda nima deyiladi?", "shimoldan janubga")
    y = ytop - 54
    items = [("Moin!", "shimol", SKY_L, SKY), ("Hallo! · Guten Tag!", "hamma joyda", GREEN_L, GREEN),
             ("Grüß Gott! · Servus!", "janub, Avstriya", HexColor("#fff3c4"), HexColor("#d99a00")),
             ("Hallo zusammen!", "kursda", TOMATO_L, TOMATO)]
    bw = (W - 2 * M - 3 * 18) / 4
    x = M
    for i, (de, uz, bg, fg) in enumerate(items):
        c.setFillColor(bg)
        c.roundRect(x, y, bw, 32, 8, stroke=0, fill=1)
        label(c, x + 10, y + 18, de, "Cand-B", 11, INK)
        label(c, x + 10, y + 6, uz, "Corb", 8.5, fg)
        if i < 2:
            c.setStrokeColor(MUTED)
            c.setLineWidth(1.2)
            ax = x + bw + 4
            c.line(ax, y + 17, ax + 10, y + 17)
            c.line(ax + 6, y + 21, ax + 10, y + 17)
            c.line(ax + 6, y + 13, ax + 10, y + 17)
        x += bw + 18


def footer(c):
    label(c, M, 18, "Nemis tili A1 · 1-dars", "Corb", 8, MUTED)
    label(c, W - M, 18, "Harflab ayting:  K - A - R - I - M - O - V", "Mono-B", 8, GREEN, "r")


def main():
    c = Canvas(str(OUT), pagesize=A4)
    c.setTitle("1-dars · ReportLab variant")
    notebook(c)
    y = header(c)
    y = intro_and_cando(c, y)
    y = sun_path(c, y)
    col_w = (W - 2 * M - 24) / 2
    yg = grammar(c, M + col_w + 24, y, col_w)
    print("left", relation_map(c, M, y, col_w))
    regions(c, 112)
    footer(c)
    c.showPage()
    c.save()
    print(OUT, "y-left", yg)


if __name__ == "__main__":
    main()
