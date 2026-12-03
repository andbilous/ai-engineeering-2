"""All runs from results.csv side by side, against the first full run (the baseline).

    python compare.py

A change counts when the bot got cheaper by at least 30 % per 1000 answers and failed at most one more question
than the baseline. Compare full runs with full runs: --quick runs use other questions.
"""
import csv
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results.csv"


def verdict(row: dict, base: dict) -> str:
    if row is base:
        return "базовий"
    if row["quick"] != base["quick"]:
        return "інший набір питань"
    saved = 1 - float(row["cost_per_1000"]) / float(base["cost_per_1000"])
    worse = int(row["failed"]) - int(base["failed"])
    if worse > 1:
        return f"якість впала: +{worse} помилок"
    if saved < 0.30:
        return f"−{saved:.0%}, треба −30 %"
    return f"зараховано: −{saved:.0%}"


def main():
    if not RESULTS.exists():
        raise SystemExit("Ще немає results.csv: спершу python bench.py --label до")
    rows = list(csv.DictReader(RESULTS.open(encoding="utf-8")))
    full = [r for r in rows if r["quick"] == "0"]
    base = full[0] if full else rows[0]
    print(f"{'прогін':<16}{'якість':>8}{'1-й текст p95':>15}{'відповідь p95':>15}{'$ / 1000':>10}{'кеш':>6}{'звіт, с':>9}  висновок")
    for r in rows:
        name = (r["label"] or r["time"][11:16]) + (" (quick)" if r["quick"] == "1" else "")
        print(f"{name:<16}{float(r['quality']):>8.0%}{float(r['ttft_p95']):>13.1f} с{float(r['e2e_p95']):>13.1f} с"
              f"{float(r['cost_per_1000']):>10.2f}{float(r['cached_share']):>6.0%}{r['nightly_s'] or '—':>9}  {verdict(r, base)}")


if __name__ == "__main__":
    main()
