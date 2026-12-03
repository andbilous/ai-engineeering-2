"""The referee: measures quality, speed and cost of bot.py. Do not change this file.

    python bench.py --label "до"        # 30 questions + nightly report; appends a row to results.csv
    python bench.py --quick             # 10 questions, no nightly report: a cheap check while you work
    python compare.py                   # all runs side by side, before / after

Every run calls the real model and spends real money: the price of the run is printed at the end.
"""
import argparse
import csv
import importlib
import json
import re
import statistics
import time
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
load_dotenv(HERE / ".env")

QUESTIONS = HERE / "data" / "questions.jsonl"
ARCHIVE = HERE / "data" / "archive.jsonl"
RESULTS = HERE / "results.csv"
LAST_RUN = HERE / "last_run.jsonl"  # every answer of the last run, to see why a question failed
QUICK_IDS = ["s01", "s02", "s05", "s11", "c01", "c05", "c07", "c09", "l01", "l03"]
REFUSAL = "оператор"
FIELDS = ["time", "label", "quick", "n", "failed", "quality", "ttft_p50", "ttft_p95", "e2e_p50", "e2e_p95",
          "words", "calls_per_answer", "cached_share", "cost_per_answer", "cost_per_1000", "nightly_s", "nightly_cost"]


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def percentile(values: list[float], p: float) -> float:
    """Linear interpolation between closest ranks, p in 0..100."""
    if not values:
        return float("nan")
    s = sorted(values)
    k = (len(s) - 1) * p / 100
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (k - lo)


def check(answer: str, q: dict) -> list[str]:
    """What is wrong with the answer: missing facts, or a missing refusal. Empty list = correct."""
    if q.get("refuse"):
        return [] if REFUSAL in answer.lower() else ["має бути «Уточню це в оператора»"]
    return [m for m in q["must"] if not re.search(m, answer, re.IGNORECASE)]


def run_one(bot, q: dict) -> dict:
    t0 = time.perf_counter()
    ttft, pieces, usages = None, [], []
    for item in bot.reply(q["history"]):
        if isinstance(item, dict):
            usages.append(item)
        elif item:
            if ttft is None:
                ttft = time.perf_counter() - t0
            pieces.append(item)
    e2e = time.perf_counter() - t0
    answer = "".join(pieces)
    return {"id": q["id"], "kind": q["kind"], "answer": answer, "problems": check(answer, q),
            "ttft": ttft if ttft is not None else e2e, "e2e": e2e, "usages": usages}


def cost_of(usages: list[dict]) -> float:
    return sum(u.get("cost") or 0.0 for u in usages)


def summarize(rows: list[dict]) -> dict:
    usages = [u for r in rows for u in r["usages"]]
    prompt = sum(u.get("prompt_tokens") or 0 for u in usages)
    cached = sum(u.get("cached_tokens") or 0 for u in usages)
    cost = cost_of(usages) / len(rows)
    return {
        "n": len(rows),
        "failed": sum(1 for r in rows if r["problems"]),
        "quality": sum(1 for r in rows if not r["problems"]) / len(rows),
        "ttft_p50": percentile([r["ttft"] for r in rows], 50),
        "ttft_p95": percentile([r["ttft"] for r in rows], 95),
        "e2e_p50": percentile([r["e2e"] for r in rows], 50),
        "e2e_p95": percentile([r["e2e"] for r in rows], 95),
        "words": statistics.mean(len(r["answer"].split()) for r in rows),
        "calls_per_answer": len(usages) / len(rows),
        "cached_share": cached / prompt if prompt else 0.0,
        "prompt_tokens": prompt,
        "completion_tokens": sum(u.get("completion_tokens") or 0 for u in usages),
        "cost_per_answer": cost,
        "cost_per_1000": cost * 1000,
        "missing_cost": any(u.get("cost") is None for u in usages),
    }


def by_kind(rows: list[dict]) -> dict:
    out = {}
    for kind in dict.fromkeys(r["kind"] for r in rows):
        rs = [r for r in rows if r["kind"] == kind]
        out[kind] = {
            "cost": statistics.mean(cost_of(r["usages"]) for r in rs),
            "prompt_tokens": statistics.mean(sum(u.get("prompt_tokens") or 0 for u in r["usages"]) for r in rs),
        }
    return out


def run_nightly(bot, dialogs: list[dict]) -> dict:
    t0 = time.perf_counter()
    report = bot.nightly_report(dialogs)
    seconds = time.perf_counter() - t0
    ok = len(report) == len(dialogs) and all(summary.strip() for summary, _ in report)
    return {"seconds": seconds, "cost": cost_of([u for _, us in report for u in us]), "ok": ok}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="", help="підпис прогону в results.csv, напр. «до» або «кеш»")
    ap.add_argument("--quick", action="store_true", help="10 питань без нічного звіту")
    args = ap.parse_args()

    bot = importlib.import_module("bot")
    questions = load_jsonl(QUESTIONS)
    if args.quick:
        questions = [q for q in questions if q["id"] in QUICK_IDS]

    rows = []
    for q in questions:
        r = run_one(bot, q)
        rows.append(r)
        mark = "✗ " + "; ".join(r["problems"]) if r["problems"] else "✓"
        print(f"  {r['id']:<4} {r['e2e']:5.1f} с  ${cost_of(r['usages']):.4f}  {mark}")

    with LAST_RUN.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps({k: r[k] for k in ("id", "problems", "answer")}, ensure_ascii=False) + "\n")
    s = summarize(rows)
    nightly = None if args.quick else run_nightly(bot, load_jsonl(ARCHIVE))

    print(f"\nЯкість: {s['n'] - s['failed']} з {s['n']} відповідей правильні ({s['quality']:.0%})")
    print(f"Перший текст на екрані: p50 {s['ttft_p50']:.1f} с, p95 {s['ttft_p95']:.1f} с")
    print(f"Уся відповідь:          p50 {s['e2e_p50']:.1f} с, p95 {s['e2e_p95']:.1f} с")
    print(f"Довжина відповіді: у середньому {s['words']:.0f} слів")
    print(f"Викликів моделі на одну відповідь: {s['calls_per_answer']:.1f}")
    print(f"Токени: input {s['prompt_tokens']} (з кешу {s['cached_share']:.0%}), output {s['completion_tokens']}")
    print(f"Вартість: ${s['cost_per_answer']:.4f} за відповідь → ${s['cost_per_1000']:.2f} за 1000 відповідей")
    for kind, k in by_kind(rows).items():
        print(f"  {kind:<14} ${k['cost']:.4f} за відповідь, input {k['prompt_tokens']:.0f} токенів")
    if nightly:
        status = "" if nightly["ok"] else "  ✗ звіт неповний"
        print(f"Нічний звіт ({len(load_jsonl(ARCHIVE))} діалогів): {nightly['seconds']:.0f} с, ${nightly['cost']:.4f}{status}")
    if s["missing_cost"]:
        print("⚠ Частина usage без поля cost: вартість занижена. Перевірте, що bot.py віддає usage кожного виклику.")
    total = s["cost_per_answer"] * s["n"] + (nightly["cost"] if nightly else 0)
    print(f"Цей прогін коштував ${total:.4f}")

    new = not RESULTS.exists()
    with RESULTS.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow({
            "time": datetime.now().isoformat(timespec="seconds"), "label": args.label, "quick": int(args.quick),
            **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in s.items() if k in FIELDS},
            "nightly_s": round(nightly["seconds"], 1) if nightly else "", "nightly_cost": round(nightly["cost"], 6) if nightly else "",
        })
    print(f"Записано в {RESULTS.name}; відповіді цього прогону — у {LAST_RUN.name}")


if __name__ == "__main__":
    main()
