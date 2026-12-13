"""Phase 0 prompt evaluation.

Runs normalise.txt over every test topic, then word_pack.txt and story.txt for each
topic x level x language pair, and saves every output with timing, tokens and cost.

    python evals/run.py                      # real run (needs ANTHROPIC_API_KEY in .env)
    python evals/run.py --mock               # no API calls; canned output
    python evals/run.py --model claude-sonnet-5-5 --pairs "German->English"
    python evals/run.py --topics 2 --levels A1-A2
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(EVALS_DIR.parent / "backend"))

from app.llm.client import LLM, CallStats, Done, Failed, Line, Reset  # noqa: E402
from app.llm.schemas import (  # noqa: E402
    PackItem,
    PackMeta,
    StoryCheck,
    StoryParagraph,
    StoryTitle,
    marked_ids,
    word_count,
)
from app.llm.tasks import normalise, stream_pack, stream_story  # noqa: E402
from app.settings import LEVELS, LanguagePair, get_secrets, get_tunables  # noqa: E402

ENV_FILE = EVALS_DIR.parent / ".env"
KEY_REJECTED = 3  # exit code phase0.ps1 watches for, to reopen .env


def _real_console() -> bool:
    """isatty() is True for NUL on Windows, so check for an actual console there."""
    if not sys.stdin.isatty():
        return False
    if sys.platform != "win32":
        return True
    import ctypes
    import msvcrt

    mode = ctypes.c_ulong()
    handle = msvcrt.get_osfhandle(sys.stdin.fileno())
    return bool(ctypes.windll.kernel32.GetConsoleMode(handle, ctypes.byref(mode)))


def ask_for_key() -> str:
    """Ask for the key with hidden input and save it to the gitignored .env."""
    import getpass

    if not _real_console():
        sys.exit(
            "ANTHROPIC_API_KEY is not set. Put it in .env at the repo root (see .env.example)."
        )
    print("No ANTHROPIC_API_KEY found. Create one at https://platform.claude.com/settings/keys")
    raw = getpass.getpass("Paste it once, then press Enter (input is hidden): ")
    # Hidden input gives no feedback, so people paste twice or hit stray keys.
    match = re.search(r"sk-ant-[A-Za-z0-9_\-]+", raw)
    if not match:
        sys.exit("No key entered (Claude API keys start with sk-ant-api03-).")
    key = match.group(0)
    lines = ENV_FILE.read_text(encoding="utf-8").splitlines() if ENV_FILE.exists() else []
    lines = [ln for ln in lines if not ln.startswith("ANTHROPIC_API_KEY=")]
    ENV_FILE.write_text("\n".join([f"ANTHROPIC_API_KEY={key}", *lines]) + "\n", encoding="utf-8")
    print(f"Saved to {ENV_FILE} (gitignored).")
    return key


async def check_key(client: Any, model: str) -> None:
    """Fail fast with a clear message before starting dozens of calls."""
    import anthropic

    try:
        await client.messages.count_tokens(
            model=model, messages=[{"role": "user", "content": "ping"}]
        )
    except anthropic.AuthenticationError:
        print(
            "The API key was rejected (invalid x-api-key). Claude API keys start with\n"
            "sk-ant-api03- and are created with 'Create Key' at\n"
            "https://platform.claude.com/settings/keys",
            file=sys.stderr,
        )
        sys.exit(KEY_REJECTED)
    except anthropic.BadRequestError as e:
        sys.exit(f"The API refused the request ({e.status_code}). Check the key in .env.")
    except anthropic.PermissionDeniedError:
        sys.exit("The API key has no access to this model/workspace.")
    except anthropic.APIConnectionError:
        sys.exit("Could not reach the Claude API. Check your internet connection.")


def stats_dict(stats: CallStats | None) -> dict[str, Any] | None:
    if stats is None:
        return None
    d = stats.to_log()
    d["errors"] = stats.errors  # local eval files may keep the validation messages
    return d


async def consume(gen: Any) -> tuple[list[Any], CallStats | None, str | None]:
    """Collect validated lines from a stream; returns (lines, stats, failure_reason)."""
    lines: list[Any] = []
    async for ev in gen:
        if isinstance(ev, Line):
            lines.append(ev.value)
        elif isinstance(ev, Reset):
            lines = []
        elif isinstance(ev, Done):
            return lines, ev.stats, None
        elif isinstance(ev, Failed):
            return lines, None, ev.reason
    return lines, None, "stream ended without Done"


async def run_job(
    llm: LLM,
    pair: LanguagePair,
    level: str,
    topic: dict[str, Any],
    model: str | None,
    count: int,
) -> dict[str, Any]:
    norm = topic["normalised"]
    key = f"{pair.key}|{norm['topic_slug']}|{norm.get('situation_slug') or '-'}|{level}"
    job: dict[str, Any] = {
        "key": key,
        "pair": pair.model_dump(),
        "level": level,
        "topic": topic["topic"],
        "situation": topic["situation"],
        "interpreted_as": norm["interpreted_as"],
    }

    t0 = time.perf_counter()
    lines, pstats, pfail = await consume(
        stream_pack(
            llm,
            pair=pair,
            level=level,
            interpreted_as=norm["interpreted_as"],
            situation=topic["situation"],
            count=count,
            model=model,
        )
    )
    items = [x for x in lines if isinstance(x, PackItem)]
    meta = next((x for x in lines if isinstance(x, PackMeta)), None)
    job["pack"] = {
        "model": pstats.model if pstats else model,
        "failed": pfail,
        "meta": meta.model_dump() if meta else None,
        "items": [i.model_dump() for i in items],
        "stats": stats_dict(pstats),
        "wall_ms": round((time.perf_counter() - t0) * 1000, 1),
    }
    if pfail:
        job["story"] = {"skipped": "pack failed"}
        return job
    job["story"] = await run_story(llm, pair, level, norm["interpreted_as"], items, model)
    return job


async def run_story(
    llm: LLM,
    pair: LanguagePair,
    level: str,
    interpreted_as: str,
    items: list[PackItem],
    model: str | None,
) -> dict[str, Any]:
    lines, sstats, sfail = await consume(
        stream_story(
            llm,
            pair=pair,
            level=level,
            interpreted_as=interpreted_as,
            items=items,
            model=model,
        )
    )
    paragraphs = [x for x in lines if isinstance(x, StoryParagraph)]
    texts = [p.text for p in paragraphs]
    found = marked_ids(texts)
    item_ids = {i.id for i in items}
    check = next((x for x in lines if isinstance(x, StoryCheck)), None)
    title = next((x for x in lines if isinstance(x, StoryTitle)), None)
    target_len = llm.tunables.story_length_words[level]
    words = word_count(texts)
    return {
        "model": sstats.model if sstats else model,
        "failed": sfail,
        "title": title.model_dump() if title else None,
        "paragraphs": [p.model_dump() for p in paragraphs],
        "check": check.model_dump() if check else None,
        "coverage": {
            "items": len(item_ids),
            "marked": len(found & item_ids),
            "missing_ids": sorted(item_ids - found),
            "unknown_ids": sorted(found - item_ids),
            "self_reported_missing": check.missing_ids if check else None,
        },
        "length": {"words": words, "target": target_len, "ratio": round(words / target_len, 2)},
        "stats": stats_dict(sstats),
    }


async def rerun_stories(
    llm: LLM, source: dict[str, Any], model: str | None, concurrency: int
) -> list[dict[str, Any]]:
    """Keep the packs of an earlier run and regenerate only the stories."""
    sem = asyncio.Semaphore(concurrency)

    async def one(job: dict[str, Any]) -> dict[str, Any]:
        job = dict(job)
        if job["pack"]["failed"]:
            return job
        items = [PackItem.model_validate(i) for i in job["pack"]["items"]]
        async with sem:
            job["story"] = await run_story(
                llm,
                LanguagePair.model_validate(job["pair"]),
                job["level"],
                job["interpreted_as"],
                items,
                model,
            )
        cov = job["story"]["coverage"]
        print(
            f"  {job['key']}: story {cov['marked']}/{cov['items']} items,"
            f" {job['story']['length']['words']}/{job['story']['length']['target']} words"
        )
        return job

    return list(await asyncio.gather(*(one(j) for j in source["jobs"])))


async def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--mock", action="store_true", help="use canned output, no API calls")
    ap.add_argument("--model", help="force one model for packs and stories")
    ap.add_argument("--pairs", nargs="*", help='e.g. "German->English" (default: settings)')
    ap.add_argument("--levels", nargs="*", default=list(LEVELS))
    ap.add_argument("--topics", type=int, default=10, help="use the first N test topics")
    ap.add_argument("--count", type=int, default=12)
    ap.add_argument("--concurrency", type=int, default=3)
    ap.add_argument("--out", type=Path, help="output dir (default evals/runs/<timestamp>)")
    ap.add_argument(
        "--stories-from",
        type=Path,
        help="results.json of an earlier run: keep its packs, regenerate only the stories",
    )
    args = ap.parse_args()

    tunables = get_tunables()
    pairs = tunables.language_pairs
    if args.pairs:
        pairs = [
            LanguagePair(target=t, learner=lr) for t, lr in (p.split("->") for p in args.pairs)
        ]

    if args.mock:
        sys.path.insert(0, str(EVALS_DIR))
        from mock_responses import responder

        from app.llm.fake import FakeAnthropic

        client: Any = FakeAnthropic(responder, delay=0.002)
    else:
        import anthropic

        secret = get_secrets().anthropic_api_key
        key = secret.get_secret_value() if secret else ask_for_key()
        client = anthropic.AsyncAnthropic(api_key=key)
        await check_key(client, tunables.default_model)

    llm = LLM(client, tunables)
    run_id = datetime.now(UTC).strftime("%Y%m%d-%H%M%S") + ("-mock" if args.mock else "")
    out = args.out or EVALS_DIR / "runs" / run_id
    out.mkdir(parents=True, exist_ok=True)

    if args.stories_from:
        source = json.loads(args.stories_from.read_text(encoding="utf-8"))
        print(f"run {run_id}: new stories for the packs of run {source['run_id']}")
        jobs = await rerun_stories(llm, source, args.model, args.concurrency)
        result = {
            **source,
            "run_id": run_id,
            "created": datetime.now(UTC).isoformat(),
            "stories_from": source["run_id"],
            "jobs": jobs,
        }
        path = out / "results.json"
        path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\nsaved {path}")
        return

    topics = json.loads((EVALS_DIR / "topics.json").read_text(encoding="utf-8"))[: args.topics]
    print(f"run {run_id}: {len(topics)} topics x {len(args.levels)} levels x {len(pairs)} pairs")

    # 1. normalise every raw topic once
    norm_results = await asyncio.gather(
        *(normalise(llm, t["topic"], t["situation"]) for t in topics)
    )
    normalisations = []
    for t, (value, stats) in zip(topics, norm_results, strict=True):
        t["normalised"] = value.model_dump() if value else None
        normalisations.append({**t, "stats": stats_dict(stats)})
        label = value.interpreted_as if value else "FAILED"
        print(f"  normalise {t['topic']!r} / {t['situation']!r} -> {label}")
    usable = [t for t in topics if t["normalised"] and t["normalised"]["ok"]]

    # 2. packs + stories
    sem = asyncio.Semaphore(args.concurrency)

    async def guarded(pair: LanguagePair, level: str, topic: dict[str, Any]) -> dict[str, Any]:
        async with sem:
            job = await run_job(llm, pair, level, topic, args.model, args.count)
            p, s = job["pack"], job["story"]
            cov = s.get("coverage")
            print(
                f"  {job['key']}: pack {'FAIL ' + p['failed'] if p['failed'] else 'ok'}"
                f" ({(p['stats'] or {}).get('first_line_ms')} ms to first line)"
                + (f", story {cov['marked']}/{cov['items']} items" if cov else "")
            )
            return job

    jobs = await asyncio.gather(
        *(guarded(pair, lv, t) for pair in pairs for lv in args.levels for t in usable)
    )

    result = {
        "run_id": run_id,
        "created": datetime.now(UTC).isoformat(),
        "mock": args.mock,
        "model_override": args.model,
        "settings": {
            "default_model": tunables.default_model,
            "strong_model_pairs": [p.model_dump() for p in tunables.strong_model_pairs],
        },
        "normalisations": normalisations,
        "jobs": jobs,
    }
    path = out / "results.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nsaved {path}")
    print(f"next: open evals/rate.html, load that file, rate; then python evals/report.py {out}")


if __name__ == "__main__":
    asyncio.run(main())
