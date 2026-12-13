"""Illustrations with the Gemini image API ("Nano Banana").

python course/tools/images.py models          # image models your key can use (free call)
python course/tools/images.py plan 1 2        # scenes, prompts and cost estimate — no image calls
python course/tools/images.py characters      # one reference sheet per main character
python course/tools/images.py build 1 2       # one scene per text -> course/art/scenes/uNN-tK.png
python course/tools/images.py build 1 1 --redo u01-t2   # draw one scene again

Settings, character looks and scene descriptions live in course/illustrations.yaml.
The key is read from GEMINI_API_KEY (environment or the repo's .env) and is sent only
in a request header, never printed. Images already on disk are never redrawn unless
asked (--redo), so an approved picture stays the same; book_html.py places them.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import yaml

sys.path.insert(0, str(Path(__file__).parent))
from course import COURSE, Text, load_texts

API = "https://generativelanguage.googleapis.com/v1beta"
ART = COURSE / "art"
SHEETS = ART / "characters"
SCENES = ART / "scenes"


def config() -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load((COURSE / "illustrations.yaml").read_text("utf-8"))
    return data


def api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY", "")
    env = COURSE.parent / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GEMINI_API_KEY":
                key = value.strip().strip('"')
    if not key:
        sys.exit("GEMINI_API_KEY is empty — add it to .env (see course/README.md).")
    return key


def call(path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    req = urllib.request.Request(
        f"{API}/{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"x-goog-api-key": api_key(), "Content-Type": "application/json"},
        method="POST" if body is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            result: dict[str, Any] = json.load(resp)
            return result
    except urllib.error.HTTPError as err:
        detail = json.loads(err.read() or b"{}").get("error", {}).get("message", "")
        hint = "  (run `images.py models` to see valid ids)" if err.code == 404 else ""
        sys.exit(f"Gemini API error {err.code}: {detail}{hint}")


# --------------------------------------------------------------------------- prompts


def people_in(t: Text, cfg: dict[str, Any]) -> list[str]:
    """Main characters who speak in the text or are named in its scene description."""
    names = list(dict.fromkeys(x.speaker for x in t.lines if x.speaker))
    scene = cfg.get("scenes", {}).get(t.id, "")
    names += [c for c in cfg["characters"] if c in scene and c not in names]
    return [n for n in names if n in cfg["characters"]]


def scene_prompt(t: Text, cfg: dict[str, Any]) -> str:
    people = people_in(t, cfg)
    scene = cfg.get("scenes", {}).get(t.id) or (
        f"A scene for the German dialog '{t.title_de}'. Situation (in Uzbek): {t.situation_uz}"
    )
    cast = "".join(f"\n- {n}: {cfg['characters'][n]}" for n in people)
    refs = (
        "\nThe attached reference sheets show these characters; draw each one exactly as on "
        "their sheet (face, hair, clothes)." if people else ""
    )
    return f"{cfg['style']}\n\nScene: {scene}" + (f"\nCharacters:{cast}" if cast else "") + refs


def sheet_prompt(name: str, cfg: dict[str, Any]) -> str:
    return (
        f"{cfg['style']}\n\nCharacter reference sheet for one textbook character, {name}: "
        f"{cfg['characters'][name]} Show the same person three times side by side: front view, "
        "three-quarter view, and a friendly half-body pose with a small wave. Plain off-white "
        "background, even spacing, no text."
    )


# --------------------------------------------------------------------------- generation


def generate(prompt: str, refs: list[Path], cfg: dict[str, Any], aspect: str) -> tuple[bytes, str]:
    parts: list[dict[str, Any]] = [{"text": prompt}]
    for ref in refs:
        parts.append({"inline_data": {"mime_type": "image/png", "data": base64.b64encode(ref.read_bytes()).decode()}})
    body = {
        "contents": [{"parts": parts}],
        "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": aspect}},
    }
    res = call(f"models/{cfg['model']}:generateContent", body)
    for cand in res.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            data = part.get("inlineData") or part.get("inline_data")
            if data:
                return base64.b64decode(data["data"]), data.get("mimeType", "image/png")
    reason = (res.get("candidates") or [{}])[0].get("finishReason") or res.get("promptFeedback")
    sys.exit(f"No image in the response (reason: {reason}). Try rewording the scene.")


def save(path: Path, data: bytes, prompt: str) -> None:
    """Write the image and, next to it, the prompt that made it (for review and redraws)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    path.with_suffix(".prompt.txt").write_text(prompt, encoding="utf-8")


def texts_in(first: int, last: int) -> list[Text]:
    out: list[Text] = []
    for n in range(first, last + 1):
        tf = load_texts(n)
        if tf:
            out += tf.texts
    return out


# --------------------------------------------------------------------------- commands


def cmd_models() -> int:
    res = call("models?pageSize=200")
    rows = [m for m in res.get("models", []) if "image" in m["name"] and "generateContent" in m.get("supportedGenerationMethods", [])]
    for m in rows:
        print(f"{m['name'].removeprefix('models/'):40} {m.get('displayName', '')}")
    if not rows:
        print("No image models found for this key.")
    return 0


def cmd_plan(first: int, last: int) -> int:
    cfg = config()
    texts = texts_in(first, last)
    todo = [t for t in texts if not (SCENES / f"{t.id}.png").exists()]
    sheets = [c for c in cfg["characters"] if not (SHEETS / f"{c}.png").exists()
              and any(c in people_in(t, cfg) for t in texts)]
    for t in texts:
        mark = "  (done)" if t not in todo else ""
        who = ", ".join(people_in(t, cfg)) or "—"
        print(f"\n{t.id}  {t.title_de}{mark}\n  characters: {who}")
        print("  scene: " + (cfg.get("scenes", {}).get(t.id) or f"(from situation) {t.situation_uz}"))
    n = len(todo) + len(sheets)
    print(f"\nTo draw: {len(sheets)} character sheets + {len(todo)} scenes = {n} images, "
          f"about ${n * cfg['usd_per_image']:.2f} at ${cfg['usd_per_image']}/image (model {cfg['model']}).")
    return 0


def cmd_characters(names: list[str]) -> int:
    cfg = config()
    for name in names or list(cfg["characters"]):
        path = SHEETS / f"{name}.png"
        if path.exists() and not names:
            continue
        print(f"drawing sheet: {name}")
        prompt = sheet_prompt(name, cfg)
        data, _ = generate(prompt, [], cfg, "16:9")
        save(path, data, prompt)
    print(f"sheets in {SHEETS}")
    return 0


def cmd_build(first: int, last: int, redo: set[str]) -> int:
    cfg = config()
    for t in texts_in(first, last):
        path = SCENES / f"{t.id}.png"
        if path.exists() and t.id not in redo:
            continue
        people = people_in(t, cfg)
        missing = [p for p in people if not (SHEETS / f"{p}.png").exists()]
        if missing:
            print(f"drawing missing sheets first: {', '.join(missing)}")
            cmd_characters(missing)
        print(f"drawing scene: {t.id}  {t.title_de}")
        prompt = scene_prompt(t, cfg)
        data, _ = generate(prompt, [SHEETS / f"{p}.png" for p in people], cfg, cfg["aspect_ratio"])
        save(path, data, prompt)
    print(f"scenes in {SCENES}")
    return 0


def main(argv: list[str]) -> int:
    sys.stdout.reconfigure(encoding="utf-8")  # German and Uzbek letters on a Windows console
    redo = {argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--redo"}
    args = [a for i, a in enumerate(argv) if not a.startswith("--") and (i == 0 or argv[i - 1] != "--redo")]
    if args == ["models"]:
        return cmd_models()
    if args[:1] == ["characters"]:
        return cmd_characters(args[1:])
    if len(args) == 3 and args[0] in ("plan", "build"):
        first, last = int(args[1]), int(args[2])
        return cmd_plan(first, last) if args[0] == "plan" else cmd_build(first, last, redo)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
