"""Draw the app icon set in the book's style (teal, coral, cream, Fraunces).

    python mobile/scripts/make_icons.py     (needs Pillow)

Writes mobile/assets: icon.png, android-icon-{foreground,background,monochrome}.png,
splash-icon.png, favicon.png, and assets/store/feature-graphic.png for Google Play.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FONT = ROOT.parent / "course" / "assets" / "fonts" / "Fraunces.ttf"
TEAL, CORAL, CREAM, WHITE = "#116468", "#DF6A4F", "#F6F0E3", "#FFFFFF"


def font(size: int) -> ImageFont.FreeTypeFont:
    f = ImageFont.truetype(str(FONT), size)
    try:  # Fraunces is a variable font: use its heaviest instance
        names = [n.decode() if isinstance(n, bytes) else n for n in f.get_variation_names()]
        f.set_variation_by_name(next(n for n in names if "Black" in n) if any("Black" in n for n in names) else names[-1])
    except (OSError, StopIteration, IndexError):
        pass
    return f


def mark(size: int, colour: str, bar: str | None, scale: float) -> Image.Image:
    """'De' with a short bar under it, centred on a transparent square."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    f = font(int(size * 0.42 * scale))
    box = d.textbbox((0, 0), "De", font=f)
    w, h = box[2] - box[0], box[3] - box[1]
    bar_h, gap = int(size * 0.045 * scale), int(size * 0.05 * scale)
    top = (size - (h + gap + bar_h)) // 2
    d.text(((size - w) // 2 - box[0], top - box[1]), "De", font=f, fill=colour)
    bw = int(w * 0.55)
    y = top + h + gap
    d.rounded_rectangle(((size - bw) // 2, y, (size + bw) // 2, y + bar_h), radius=bar_h // 2, fill=bar or colour)
    return img


def on(bg: str, size: int, layer: Image.Image) -> Image.Image:
    img = Image.new("RGBA", (size, size), bg)
    img.alpha_composite(layer)
    return img


def main() -> None:
    (ASSETS / "store").mkdir(parents=True, exist_ok=True)
    on(TEAL, 1024, mark(1024, WHITE, CORAL, 1.0)).convert("RGB").save(ASSETS / "icon.png")
    # Android adaptive icon: the launcher crops to the middle ~66%, so the mark is smaller.
    mark(1024, WHITE, CORAL, 0.62).save(ASSETS / "android-icon-foreground.png")
    Image.new("RGB", (1024, 1024), TEAL).save(ASSETS / "android-icon-background.png")
    mark(1024, WHITE, None, 0.62).save(ASSETS / "android-icon-monochrome.png")
    mark(1024, TEAL, CORAL, 1.0).save(ASSETS / "splash-icon.png")
    on(TEAL, 48, mark(48, WHITE, CORAL, 1.0)).save(ASSETS / "favicon.png")
    # Play Store icon (512 px, no transparency) and feature graphic (1024x500).
    on(TEAL, 512, mark(512, WHITE, CORAL, 1.0)).convert("RGB").save(ASSETS / "store" / "play-icon-512.png")
    fg = Image.new("RGB", (1024, 500), CREAM)
    fg.paste(on(TEAL, 300, mark(300, WHITE, CORAL, 1.0)).convert("RGB"), (80, 100))
    d = ImageDraw.Draw(fg)
    d.text((430, 150), "Nemis tili", font=font(86), fill=TEAL)
    d.text((434, 270), "A1–A2 · audio · mashqlar", font=ImageFont.truetype(str(FONT.parent / "Inter.ttf"), 34), fill="#1F2A2B")
    fg.save(ASSETS / "store" / "feature-graphic.png")
    print("icons written to", ASSETS)


if __name__ == "__main__":
    main()
