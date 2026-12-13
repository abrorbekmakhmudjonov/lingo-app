"""Generate course audio with Google Cloud Text-to-Speech.

python course/tools/audio.py plan 1 2      # who speaks what, character count — no API calls
python course/tools/audio.py voices        # German voices available for your key
python course/tools/audio.py build 1 2     # MP3 per text -> course/build/audio/uNN-tK.mp3

The key is read from GOOGLE_TTS_API_KEY (environment or the repo's .env) and is
sent only in a request header, never printed. Each spoken line is cached by
(voice, rate, text), so rebuilding after a correction pays only for changed lines.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import sys
import urllib.error
import urllib.request
import wave
from pathlib import Path
from typing import Any

import lameenc
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from course import COURSE, Text, book_order, load_texts

API = "https://texttospeech.googleapis.com/v1"
OUT = COURSE / "build" / "audio"
CACHE = OUT / ".cache"
RATE_HZ = 24000
SPEAKING_RATE = 0.9  # a little slower than normal for A1
PAUSE_LINE_MS, PAUSE_INTRO_MS = 700, 1200
# Most natural first; the first family that has enough voices of a gender wins.
FAMILIES = ("Chirp3-HD", "Neural2", "Wavenet")
NUMBERS = [
    "null",
    "eins",
    "zwei",
    "drei",
    "vier",
    "fünf",
    "sechs",
    "sieben",
    "acht",
    "neun",
    "zehn",
    "elf",
    "zwölf",
    "dreizehn",
    "vierzehn",
    "fünfzehn",
]


def api_key() -> str:
    key = os.environ.get("GOOGLE_TTS_API_KEY", "")
    env = COURSE.parent / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "GOOGLE_TTS_API_KEY":
                key = value.strip().strip('"')
    if not key:
        sys.exit("GOOGLE_TTS_API_KEY is empty — add it to .env (see course/README.md).")
    return key


def call(path: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    req = urllib.request.Request(
        f"{API}/{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"X-Goog-Api-Key": api_key(), "Content-Type": "application/json"},
        method="POST" if body is not None else "GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            result: dict[str, Any] = json.load(resp)
            return result
    except urllib.error.HTTPError as err:
        detail = json.loads(err.read() or b"{}").get("error", {}).get("message", "")
        sys.exit(f"Google TTS error {err.code}: {detail}")


# --------------------------------------------------------------------------- casting


def german_voices() -> list[dict[str, Any]]:
    voices: list[dict[str, Any]] = call("voices?languageCode=de-DE")["voices"]
    return [v for v in voices if "de-DE" in v["languageCodes"]]


def pool(voices: list[dict[str, Any]], gender: str) -> list[str]:
    want = "FEMALE" if gender == "f" else "MALE"
    for family in FAMILIES:
        names = sorted(
            v["name"] for v in voices if f"-{family}-" in v["name"] and v["ssmlGender"] == want
        )
        if len(names) >= 3:
            return names
    return sorted(v["name"] for v in voices if v["ssmlGender"] == want)


def load_cast() -> dict[str, Any]:
    data: dict[str, Any] = yaml.safe_load((COURSE / "audio_cast.yaml").read_text("utf-8"))
    return data


def resolve_cast(voices: list[dict[str, Any]] | None) -> dict[str, tuple[str, str]]:
    """role -> (gender, voice). Without a voice list, voice is '?' (plan mode)."""
    cast = load_cast()
    fixed = {"narrator": cast["narrator"], "announcer": cast["announcer"], **cast["main"]}
    pools = {g: (pool(voices, g) if voices else []) for g in ("f", "m")}
    taken: dict[str, int] = {"f": 0, "m": 0}
    out: dict[str, tuple[str, str]] = {}
    for role, spec in fixed.items():
        g = spec["gender"]
        if spec.get("voice"):
            out[role] = (g, spec["voice"])
        elif pools[g]:
            out[role] = (g, pools[g][taken[g] % len(pools[g])])
            taken[g] += 1
        else:
            out[role] = (g, "?")
    for role, g in cast["minor"].items():
        out[role] = (g, "pool")
    return out


def voices_for_text(
    t: Text, cast: dict[str, tuple[str, str]], voices: list[dict[str, Any]] | None
) -> dict[str, str]:
    """Speaker -> voice for one text; minor roles get a pool voice not used in this text."""
    speakers = list(dict.fromkeys(x.speaker for x in t.lines if x.speaker))
    missing = [s for s in speakers if s not in cast]
    if missing:
        sys.exit(f"{t.id}: add {missing} to course/audio_cast.yaml")
    chosen = {s: cast[s][1] for s in speakers if cast[s][1] != "pool"}
    for s in speakers:
        if s in chosen:
            continue
        g = cast[s][0]
        reserved = {v for _, v in cast.values() if v not in ("pool", "?")}
        options = [v for v in (pool(voices, g) if voices else []) if v not in reserved]
        # stable choice per speaker name, skipping voices already in this text
        start = int(hashlib.sha1(s.encode()).hexdigest(), 16) % max(len(options), 1)
        rotated = options[start:] + options[:start]
        chosen[s] = next((v for v in rotated if v not in chosen.values()), "?")
    return chosen


# --------------------------------------------------------------------------- synthesis


def script(
    t: Text, unit: int, number: int, cast_text: dict[str, str], cast: dict[str, tuple[str, str]]
) -> list[tuple[str, str]]:
    """(voice, sentence) list for one text, starting with 'Lektion 1, Text 2.'"""
    intro = f"Lektion {NUMBERS[unit] if unit < len(NUMBERS) else unit}, Text {NUMBERS[number]}."
    lines = [(cast["narrator"][1], intro)]
    reader = cast["announcer" if "Durchsage" in t.title_de else "narrator"][1]
    lines += [(cast_text[x.speaker] if x.speaker else reader, x.de) for x in t.lines]
    lines += [(reader, x.de) for x in t.body]
    return lines


def synth(voice: str, text: str) -> bytes:
    """PCM frames (16-bit mono, 24 kHz) for one sentence, cached on disk."""
    key = hashlib.sha1(f"{voice}|{SPEAKING_RATE}|{text}".encode()).hexdigest()
    path = CACHE / f"{key}.wav"
    if not path.exists():
        body = {
            "input": {"text": text},
            "voice": {"languageCode": "de-DE", "name": voice},
            "audioConfig": {
                "audioEncoding": "LINEAR16",
                "sampleRateHertz": RATE_HZ,
                "speakingRate": SPEAKING_RATE,
            },
        }
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(base64.b64decode(call("text:synthesize", body)["audioContent"]))
    with wave.open(io.BytesIO(path.read_bytes())) as w:
        frames: bytes = w.readframes(w.getnframes())
    return frames


def silence(ms: int) -> bytes:
    return b"\x00\x00" * (RATE_HZ * ms // 1000)


def to_mp3(pcm: bytes) -> bytes:
    enc = lameenc.Encoder()
    enc.set_bit_rate(96)
    enc.set_in_sample_rate(RATE_HZ)
    enc.set_channels(1)
    enc.set_quality(2)
    return bytes(enc.encode(pcm) + enc.flush())


def run(first: int, last: int, build: bool) -> int:
    voices = german_voices() if build else None
    cast = resolve_cast(voices)
    total = 0
    for unit in range(first, last + 1):
        texts = load_texts(unit)
        if not texts:
            continue
        jobs: list[tuple[str, str, list[tuple[str, str]]]] = []
        for number, t in enumerate(texts.texts, 1):
            cast_text = voices_for_text(t, cast, voices)
            who = ", ".join(f"{s}={v}" for s, v in cast_text.items()) or "narrator"
            jobs.append(
                (
                    f"u{unit:02d}-t{number}",
                    f"Audio {unit}.{number} · {who}",
                    script(t, unit, number, cast_text, cast),
                )
            )
        # telc listening tasks whose text lives in the exercise (source_de)
        numbers = book_order(texts)  # the exercise number printed in the book
        for x in texts.exercises:
            source = (x.model_extra or {}).get("source_de")
            if source and "Hören" in x.instruction_uz:
                n = numbers[x.id]
                intro = f"Lektion {NUMBERS[unit]}, Übung {NUMBERS[n]}."
                jobs.append(
                    (
                        f"u{unit:02d}-x{n:02d}",
                        f"listening task {x.id}",
                        [(cast["narrator"][1], intro), (cast["narrator"][1], source)],
                    )
                )
        for name, label, lines in jobs:
            chars = sum(len(s) for _, s in lines)
            total += chars
            print(f"{name} ({label}) {chars} chars")
            if build:
                pcm = b""
                for i, (voice, sentence) in enumerate(lines):
                    pcm += synth(voice, sentence) + silence(
                        PAUSE_INTRO_MS if i == 0 else PAUSE_LINE_MS
                    )
                OUT.mkdir(parents=True, exist_ok=True)
                (OUT / f"{name}.mp3").write_bytes(to_mp3(pcm))
    print(f"{total} characters" + (f" -> {OUT}" if build else " (plan only, nothing sent)"))
    return 0


def main(argv: list[str]) -> int:
    if argv == ["voices"]:
        for v in sorted(german_voices(), key=lambda v: v["name"]):
            print(f"{v['name']:32} {v['ssmlGender']}")
        return 0
    if len(argv) == 3 and argv[0] in ("plan", "build"):
        return run(int(argv[1]), int(argv[2]), build=argv[0] == "build")
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
