"""Phase 0 report: ratings per pair and level, story coverage, latency and cost per pack.

    python evals/report.py evals/runs/<run_id>                 # ratings*.json in that folder
    python evals/report.py evals/runs/<run_id> --ratings a.json b.json
    python evals/report.py evals/runs/<run_id> --apply  # pairs < 4.0 -> strong_model_pairs

Writes report.md next to results.json and prints it.
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parent
SETTINGS = EVALS_DIR.parent / "backend" / "settings.json"
CRITERIA = ("translation", "level_fit", "naturalness")
THRESHOLD = 4.0


def mean(xs: list[float]) -> float | None:
    return round(statistics.fmean(xs), 2) if xs else None


def pct(xs: list[float], q: float) -> float | None:
    if not xs:
        return None
    s = sorted(xs)
    return round(s[min(len(s) - 1, int(q * len(s)))], 1)


def fmt(x: Any) -> str:
    return "–" if x is None else str(x)


def load_ratings(paths: list[Path]) -> dict[str, list[dict[str, Any]]]:
    """item key -> list of rating dicts (one per rater)."""
    out: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in paths:
        data = json.loads(p.read_text(encoding="utf-8"))
        for key, r in data.get("ratings", {}).items():
            if all(isinstance(r.get(c), int) for c in CRITERIA):
                out[key].append(r)
    return out


def build(run_dir: Path, rating_paths: list[Path]) -> tuple[str, list[dict[str, str]]]:
    res = json.loads((run_dir / "results.json").read_text(encoding="utf-8"))
    ratings = load_ratings(rating_paths)
    jobs = res["jobs"]

    by_pair: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    by_pair_level: dict[tuple[str, str], list[float]] = defaultdict(list)
    rated_items = 0
    for job in jobs:
        pair = f"{job['pair']['target']}->{job['pair']['learner']}"
        for item in job["pack"]["items"]:
            for r in ratings.get(f"{job['key']}#{item['id']}", []):
                rated_items += 1
                for c in CRITERIA:
                    by_pair[pair][c].append(r[c])
                    by_pair[pair]["all"].append(r[c])
                    by_pair_level[(pair, job["level"])].append(r[c])

    L: list[str] = [f"# Prompt eval report — run `{res['run_id']}`", ""]
    if res.get("mock"):
        L += ["> **Mock run** — canned output, not real model quality.", ""]
    L += [
        f"- Jobs (topic × level × pair): {len(jobs)}",
        f"- Model override: {res.get('model_override') or 'none (settings routing)'}",
        f"- Ratings loaded: {rated_items} item ratings from {len(rating_paths)} file(s)",
        "",
    ]

    # normalisation
    L += [
        "## Topic normalisation",
        "",
        "| Raw topic | Situation | → slug | situation slug | Label |",
        "|---|---|---|---|---|",
    ]
    for n in res["normalisations"]:
        v = n["normalised"] or {}
        L.append(
            f"| {n['topic']} | {n['situation'] or ''} | {fmt(v.get('topic_slug'))} | "
            f"{fmt(v.get('situation_slug'))} | {fmt(v.get('interpreted_as'))} |"
        )
    L.append("")

    # ratings
    flagged: list[dict[str, str]] = []
    L += ["## Ratings (1–5)", ""]
    if not rated_items:
        L += [
            "No ratings yet. Rate the items in `evals/rate.html` and save the JSON into this "
            "run folder.",
            "",
        ]
    else:
        L += [
            "| Pair | Translation | Level fit | Naturalness | **Overall** | Verdict |",
            "|---|---|---|---|---|---|",
        ]
        for pair, d in sorted(by_pair.items()):
            overall = mean(d["all"])
            bad = overall is not None and overall < THRESHOLD
            if bad:
                t, lr = pair.split("->")
                flagged.append({"target": t, "learner": lr})
            L.append(
                f"| {pair} | {fmt(mean(d['translation']))} | {fmt(mean(d['level_fit']))} | "
                f"{fmt(mean(d['naturalness']))} | **{fmt(overall)}** | "
                f"{'below 4 → strong model' if bad else 'ok'} |"
            )
        L += ["", "| Pair | Level | Mean | Ratings |", "|---|---|---|---|"]
        for (pair, lv), xs in sorted(by_pair_level.items()):
            L.append(f"| {pair} | {lv} | {fmt(mean(xs))} | {len(xs) // len(CRITERIA)} |")
        L.append("")

    # validity, latency & cost
    packs = [j["pack"] for j in jobs]
    ok_packs = [p for p in packs if not p["failed"]]
    first = [p["stats"]["first_line_ms"] for p in ok_packs if p["stats"]["first_line_ms"]]
    total = [p["stats"]["total_ms"] for p in ok_packs]
    pcost = [p["stats"]["cost_usd"] for p in ok_packs]
    retried = sum(1 for p in ok_packs if p["stats"]["attempts"] > 1)
    cache_hits = sum(1 for p in ok_packs if p["stats"]["cache"] == "hit")
    stories = [j["story"] for j in jobs if "coverage" in j["story"]]
    scost = [s["stats"]["cost_usd"] for s in stories if s["stats"]]
    stotal = [s["stats"]["total_ms"] for s in stories if s["stats"]]

    L += [
        "## Packs: validity, latency, cost",
        "",
        f"- Valid packs: {len(ok_packs)}/{len(packs)} (needed a retry: {retried}; "
        f"system-prompt cache hits: {cache_hits})",
        f"- Time to first line: median {fmt(pct(first, 0.5))} ms, p90 {fmt(pct(first, 0.9))} ms "
        f"(target < 2000 ms)",
        f"- Total time per pack: median {fmt(pct(total, 0.5))} ms, p90 {fmt(pct(total, 0.9))} ms",
        f"- Cost per pack: mean ${fmt(pcost and round(statistics.fmean(pcost), 5))}, "
        f"total ${round(sum(pcost), 4)}",
        "",
    ]
    for p in packs:
        if p["failed"]:
            L.append(f"  - failed pack: {p['failed']} — {p['stats'] and p['stats']['errors']}")

    # story coverage
    items_total = sum(s["coverage"]["items"] for s in stories)
    marked_total = sum(s["coverage"]["marked"] for s in stories)
    need_regen = sum(1 for s in stories if len(s["coverage"]["missing_ids"]) >= 2)
    ratios = [s["length"]["ratio"] for s in stories]
    L += [
        "## Stories",
        "",
        f"- Item coverage: {marked_total}/{items_total} = "
        f"{fmt(items_total and round(100 * marked_total / items_total, 1))}% (target ≥ 95%)",
        f"- Stories missing ≥ 2 items (the app would regenerate): {need_regen}/{len(stories)}",
        f"- Length vs target: median ratio {fmt(pct(ratios, 0.5))} (target 0.9–1.1); "
        f"outside ±10%: {sum(1 for r in ratios if not 0.9 <= r <= 1.1)}/{len(ratios)}",
        f"- Total time per story: median {fmt(pct(stotal, 0.5))} ms; "
        f"cost per story: mean ${fmt(scost and round(statistics.fmean(scost), 5))}",
        "",
        "| Job | Marked | Missing ids | Words / target |",
        "|---|---|---|---|",
    ]
    for j in jobs:
        s = j["story"]
        if "coverage" in s:
            c = s["coverage"]
            L.append(
                f"| {j['key'].replace('|', ' · ')} | {c['marked']}/{c['items']} | "
                f"{c['missing_ids'] or ''} | "
                f"{s['length']['words']} / {s['length']['target']} |"
            )
    L.append("")

    if flagged:
        L += [
            "## Action",
            "",
            "Pairs below 4.0 — add to `strong_model_pairs` and re-run with Sonnet:",
            *[f"- {f['target']}->{f['learner']}" for f in flagged],
            "",
        ]
    return "\n".join(L), flagged


def apply(flagged: list[dict[str, str]]) -> list[str]:
    data = json.loads(SETTINGS.read_text(encoding="utf-8"))
    pairs = data.setdefault("strong_model_pairs", [])
    added = []
    for f in flagged:
        if f not in pairs:
            pairs.append(f)
            added.append(f"{f['target']}->{f['learner']}")
    SETTINGS.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return added


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("run_dir", type=Path)
    ap.add_argument("--ratings", nargs="*", type=Path)
    ap.add_argument("--apply", action="store_true", help="add flagged pairs to settings.json")
    args = ap.parse_args()

    paths = args.ratings or sorted(args.run_dir.glob("ratings*.json"))
    text, flagged = build(args.run_dir, paths)
    (args.run_dir / "report.md").write_text(text, encoding="utf-8")
    print(text)
    if args.apply and flagged:
        added = apply(flagged)
        print(f"\nAdded to strong_model_pairs: {added or 'nothing new'}")
        print("Re-run them: python evals/run.py --pairs " + " ".join(f'"{a}"' for a in added))


if __name__ == "__main__":
    main()
