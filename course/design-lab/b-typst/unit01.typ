// Variant B — Typst
// Fonts: Bahnschrift = display/headings · Cambria = German · Segoe UI = Uzbek/UI · Consolas = letters · Ink Free = hand notes
#let navy = rgb("#14213d")
#let gold = rgb("#fca311")
#let sun = rgb("#ffd166")
#let teal = rgb("#2a9d8f")
#let red = rgb("#e76f51")
#let plum = rgb("#7b5ea7")
#let night = rgb("#22315c")
#let grey = rgb("#eef0f2")
#let muted = rgb("#6c757d")
#let ink = rgb("#1b1f24")

#let disp = "Bahnschrift"
#let de-font = "Cambria"
#let uz-font = "Segoe UI"
#let mono = "Consolas"
#let hand = "Ink Free"

#set page(paper: "a4", margin: 0pt)
#set text(font: uz-font, size: 8.4pt, fill: ink, lang: "uz")
#set par(leading: 0.5em)

#let de(body) = text(font: de-font, body)
#let head(title, sub) = block(below: 2.4mm, {
  text(font: disp, weight: "bold", size: 11pt, fill: navy, upper(title))
  h(2mm)
  text(size: 7pt, fill: muted, sub)
})

// ---------- 24h clock ----------
#let clock(ro, ri) = {
  let pad = 2mm
  let pt(hh, r) = {
    let a = (hh / 24 * 360 - 90) * 1deg
    (ro + pad + r * calc.cos(a), ro + pad + r * calc.sin(a))
  }
  let wedge(h1, h2, fill) = {
    let n = calc.max(2, int((h2 - h1) * 4))
    let outer = range(n + 1).map(i => pt(h1 + (h2 - h1) * i / n, ro))
    let inner = range(n + 1).rev().map(i => pt(h1 + (h2 - h1) * i / n, ri))
    place(polygon(fill: fill, stroke: white + 1.2pt, ..outer, ..inner))
  }
  let label(hh, r, body, w: 14mm) = {
    let p = pt(hh, r)
    place(dx: p.at(0) - w / 2, dy: p.at(1) - 1.6mm, box(width: w, align(center, body)))
  }
  box(width: 2 * ro + 2 * pad, height: 2 * ro + 2 * pad, {
    wedge(22, 24, night)
    wedge(0, 5, night)
    wedge(5, 11, gold)
    wedge(11, 18, sun)
    wedge(18, 22, plum)
    for hh in (0, 6, 12, 18) {
      label(hh, ri - 3mm, text(font: mono, size: 6.5pt, fill: muted, str(hh)), w: 8mm)
    }
    let c = pt(0, 0mm)
    place(dx: c.at(0) - 9mm, dy: c.at(1) - 3.6mm, box(width: 18mm, align(center, stack(spacing: 1.2mm,
      text(font: disp, weight: "bold", size: 12pt, fill: navy, "24 h"),
      text(size: 6.5pt, fill: muted, "bir kun")))))
    let w(t, col) = text(font: de-font, weight: "bold", size: 7.6pt, fill: col, t)
    label(8, (ro + ri) / 2, w("Morgen", navy))
    label(14.5, (ro + ri) / 2, w("Tag", navy))
    label(20, (ro + ri) / 2, w("Abend", white))
    label(1.5, (ro + ri) / 2, w("Nacht", white))
  })
}

#let greet(col, de-txt, uz-txt, time) = grid(columns: (3mm, 1fr, auto), column-gutter: 2.2mm, align: horizon,
  box(width: 3mm, height: 3mm, radius: 1pt, fill: col),
  stack(spacing: 1.2mm, de(text(weight: "bold", size: 10.5pt, de-txt)), text(size: 7pt, fill: muted, uz-txt)),
  text(font: mono, size: 7.5pt, fill: muted, time))

// ---------- waffle ----------
#let waffle() = {
  let cats = ((22, navy, "ibora"), (5, teal, "ot"), (4, rgb("#8ecae6"), "ravish"), (3, plum, "feʼl"), (3, rgb("#b8a6d9"), "olmosh, bogʻl."), (17, gold, "qoʻshimcha"))
  let cells = ()
  for c in cats { for i in range(c.at(0)) { cells.push(c.at(1)) } }
  grid(columns: 27, gutter: 0.9mm, ..cells.map(f => box(width: 3.3mm, height: 3.3mm, radius: 0.6pt, fill: f)))
  v(1.8mm)
  stack(dir: ltr, spacing: 3mm, ..cats.map(c => stack(dir: ltr, spacing: 1mm,
    box(width: 2.4mm, height: 2.4mm, radius: 0.6pt, fill: c.at(1)),
    text(size: 6.8pt, fill: muted, str(c.at(0)) + " " + c.at(2)))))
}

// ---------- sidebar ----------
#let step(n, label, on: false) = grid(columns: (5mm, 1fr), column-gutter: 2mm, align: horizon,
  circle(radius: 2.3mm, fill: if on { gold } else { none }, stroke: if on { none } else { white.transparentize(55%) + 0.8pt },
    align(center + horizon, text(size: 6.5pt, weight: "bold", fill: if on { navy } else { white.transparentize(30%) }, str(n)))),
  text(size: 8pt, fill: if on { gold } else { white.transparentize(25%) }, weight: if on { "bold" } else { "regular" }, label))

#let cando(icon, body) = grid(columns: (6mm, 1fr, 3.5mm), column-gutter: 1.6mm, align: horizon,
  text(font: mono, weight: "bold", size: 9pt, fill: gold, icon), text(size: 8.2pt, fill: white, body),
  box(width: 3.3mm, height: 3.3mm, radius: 1pt, stroke: white + 0.8pt))

#let sidebar = block(width: 100%, height: 100%, fill: navy, inset: (x: 7mm, top: 12mm, bottom: 10mm), {
  text(font: disp, size: 7.5pt, fill: gold, tracking: 0.18em, "DARS · LEKTION")
  block(above: 4mm, below: 6mm, text(font: disp, weight: "bold", size: 120pt, fill: white, top-edge: "cap-height", bottom-edge: "baseline", "1"))
  box(fill: gold, inset: (x: 2.2mm, y: 1.2mm), radius: 1pt, text(font: disp, weight: "bold", size: 8pt, fill: navy, "A1"))
  h(1.5mm)
  box(stroke: white + 0.6pt, inset: (x: 2.2mm, y: 1.2mm), radius: 1pt, text(font: disp, size: 8pt, fill: white, "telc · Sprechen 1"))
  v(9mm)
  text(font: disp, size: 7.5pt, fill: white.transparentize(40%), tracking: 0.14em, "DARS TUZILISHI")
  v(2.4mm)
  stack(spacing: 2.6mm, step(1, "Mavzuga kirish", on: true), step(2, "Matnlar"), step(3, "Grammatika"), step(4, "telc"), step(5, "Qoʻshimcha"), step(6, "Takrorlash"))
  v(10mm)
  text(font: disp, size: 7.5pt, fill: white.transparentize(40%), tracking: 0.14em, "MEN … QILA OLAMAN")
  v(2.6mm)
  stack(spacing: 3.6mm,
    cando("Hi", [Salomlasha va xayrlasha olaman]),
    cando("ID", [Oʻzimni tanishtira olaman]),
    cando("AB", [Ismimni harflab ayta olaman]))
  v(1fr)
  text(font: hand, size: 12pt, fill: gold, "Harflab ayting:")
  v(1mm)
  text(font: mono, weight: "bold", size: 10.5pt, fill: white, tracking: 0.12em, "K·A·R·I·M·O·V")
  v(6mm)
  line(length: 100%, stroke: white.transparentize(70%) + 0.5pt)
  v(1.5mm)
  text(size: 6.8pt, fill: white.transparentize(40%), "Nemis tili A1 · 1-dars · 1-bet")
})

// ---------- main ----------
#let pair(s, d) = (box(width: 100%, fill: rgb("#e3e8f2"), radius: 1.5pt, inset: (x: 2mm, y: 1.3mm), align(right, de(text(size: 9.5pt, fill: navy, s)))), align(center + horizon, text(fill: muted, "⟷")), box(width: 100%, fill: rgb("#fbe4dc"), radius: 1.5pt, inset: (x: 2mm, y: 1.3mm), de(text(size: 9.5pt, fill: rgb("#a8432a"), d))))

#let conj = table(
  columns: (1fr, 1fr, 1fr), stroke: none, inset: (x: 1.6mm, y: 1.25mm),
  fill: (x, y) => if y == 0 { navy } else if calc.odd(y) { grey } else { white },
  table.header(..("olmosh", "sein", "heißen").map(t => text(fill: white, weight: "bold", size: 7.5pt, t))),
  ..(("ich", "bin", "e"), ("du", "bist", "st"), ("er / sie / es", "ist", "t"), ("wir", "sind", "en"), ("ihr", "seid", "t"), ("sie / Sie", "sind", "en"))
    .map(r => (text(fill: muted, r.at(0)), de(text(weight: "bold", fill: plum, r.at(1))),
      de[heiß#text(weight: "bold", fill: red, if r.at(2) == "st" { "t" } else { r.at(2) })]))
    .flatten(),
)

#let slot(body, fill: white, col: ink) = box(width: 100%, fill: fill, stroke: if fill == white { 0.6pt + rgb("#ced4da") } else { none }, radius: 1.5pt, inset: (x: 2mm, y: 1.6mm), de(text(fill: col, size: 9.5pt, body)))

#let main = block(height: 297mm, inset: (left: 9mm, right: 11mm, top: 13mm, bottom: 12mm), {
  stack(spacing: 3mm,
    text(font: de-font, weight: "bold", size: 52pt, fill: navy, top-edge: "cap-height", bottom-edge: "baseline", "Hallo!"),
    text(font: disp, size: 15pt, fill: muted, "Salomlashish va tanishuv"))
  v(3.5mm)
  block(stroke: (left: gold + 2pt), inset: (left: 3.5mm, y: 0.5mm), text(size: 8.8pt, [
    Bu darsda nemischa salomlashish, xayrlashish va oʻzingizni tanishtirishni oʻrganasiz.
    Nemis tilida rasmiy #de[*Sie*] va norasmiy #de[*du*] murojaat bor: notanish va katta yoshdagi
    odamlarga #de[*Sie*], doʻstlar va oilaga #de[*du*] deyiladi.]))
  v(1fr)

  head("Kun davomida", "qachon qaysi salom?")
  grid(columns: (auto, 1fr), column-gutter: 5mm, align: horizon,
    clock(23mm, 13mm),
    stack(spacing: 3.3mm,
      greet(gold, "Guten Morgen!", "Xayrli tong", "05–11"),
      greet(sun, "Guten Tag!", "Xayrli kun", "11–18"),
      greet(plum, "Guten Abend!", "Xayrli kech", "18–22"),
      greet(night, "Gute Nacht!", "Xayrli tun · uxlashdan oldin", "22+"),
      text(font: hand, size: 11pt, fill: red, [Hallo! · Tschüs! — istalgan vaqtda, norasmiy])))
  v(1fr)

  head("Sie ↔ du", "rasmiylik shkalasi")
  box(width: 100%, height: 2.2mm, radius: 1.1mm, fill: gradient.linear(navy, teal, red))
  v(0.8mm)
  grid(columns: (1fr, 1fr),
    text(size: 7pt, weight: "bold", fill: navy, "Sie · rasmiy — notanish, ofis"),
    align(right, text(size: 7pt, weight: "bold", fill: red, "doʻst, oila, kursdosh — norasmiy · du")))
  v(1.8mm)
  grid(columns: (1fr, 9mm, 1fr), row-gutter: 1.2mm,
    ..pair("Guten Tag!", "Hallo!"), ..pair("Wie heißen Sie?", "Wie heißt du?"),
    ..pair("Wie geht es Ihnen?", "Wie geht's?"), ..pair("Und Ihnen?", "Und dir?"),
    ..pair("Auf Wiedersehen!", "Tschüs!"))
  v(1fr)

  grid(columns: (1fr, 1fr), column-gutter: 6mm,
    {
      head("sein · heißen", "feʼl shaxsga qarab")
      conj
      v(1mm)
      text(size: 6.8pt, fill: muted, [#text(fill: plum, weight: "bold")[■] notoʻgʻri feʼl  #text(fill: red, weight: "bold")[■] qoʻshimcha])
    },
    {
      head("W-Frage", "feʼl 2-oʻrinda")
      grid(columns: (1fr, 1.1fr, 1.2fr), column-gutter: 1.2mm, row-gutter: 1.2mm,
        text(size: 6.8pt, fill: muted, "1"), text(size: 6.8pt, weight: "bold", fill: red, "2 · FEʼL"), text(size: 6.8pt, fill: muted, "…"),
        slot("Wie"), slot("heißen", fill: red, col: white), slot("Sie?"),
        slot("Wer"), slot("ist", fill: red, col: white), slot("das?"),
        slot("Wie"), slot("geht", fill: red, col: white), slot("es Ihnen?"))
      v(3mm)
      head("Mintaqalar", "shimol → janub")
      let reg(c, t, s) = box(width: 100%, fill: c, radius: 1.5pt, inset: (x: 2mm, y: 1.5mm),
        grid(columns: (auto, 1fr), de(text(weight: "bold", size: 9pt, t)), align(right, text(size: 6.8pt, fill: muted, s))))
      stack(spacing: 1mm,
        reg(rgb("#dbe9f6"), "Moin!", "N · shimol"),
        reg(grey, "Hallo! · Guten Tag!", "hamma joyda"),
        reg(rgb("#fde8c8"), "Grüß Gott! · Servus!", "S · janub, Avstriya"))
    })
  v(1fr)
  head("Lugʻat", "37 asosiy + 17 qoʻshimcha = 54")
  waffle()
})

#grid(columns: (56mm, 1fr), sidebar, main)
