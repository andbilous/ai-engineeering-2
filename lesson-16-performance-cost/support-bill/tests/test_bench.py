"""The referee itself, with a fake bot: no network, no money.

    pytest
"""
import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import bench  # noqa: E402

Q = {"id": "s02", "kind": "просте", "history": [{"role": "user", "content": "?"}], "must": [r"80\s*грн"], "refuse": False}
REFUSE = {"id": "s12", "kind": "просте", "history": [{"role": "user", "content": "?"}], "must": [], "refuse": True}
USAGE = {"model": "m", "prompt_tokens": 1000, "cached_tokens": 512, "completion_tokens": 50, "cost": 0.002}


def fake_bot(pieces):
    def reply(history):
        yield USAGE
        yield from pieces
    return SimpleNamespace(reply=reply, nightly_report=lambda ds: [("ok", [USAGE]) for _ in ds])


def test_percentile():
    assert bench.percentile([1, 2, 3, 4, 5], 50) == 3
    assert bench.percentile([1, 2, 3, 4, 5], 100) == 5
    assert abs(bench.percentile([1, 2], 95) - 1.95) < 1e-9


def test_check_facts_and_refusal():
    assert bench.check("Доставка коштує 80 грн.", Q) == []
    assert bench.check("Доставка платна.", Q) != []
    assert bench.check("Уточню це в оператора.", REFUSE) == []
    assert bench.check("Так, у нас є вакансії.", REFUSE) != []


def test_run_one_collects_text_and_usage():
    r = bench.run_one(fake_bot(["Доставка ", "коштує 80 грн."]), Q)
    assert r["answer"] == "Доставка коштує 80 грн." and r["problems"] == []
    assert r["usages"] == [USAGE]
    assert 0 <= r["ttft"] <= r["e2e"]


def test_summary_counts_cache_and_cost():
    rows = [bench.run_one(fake_bot(["80 грн"]), Q), bench.run_one(fake_bot(["платна"]), Q)]
    s = bench.summarize(rows)
    assert s["failed"] == 1 and s["quality"] == 0.5
    assert abs(s["cached_share"] - 0.512) < 1e-9
    assert abs(s["cost_per_1000"] - 2.0) < 1e-9
    assert s["calls_per_answer"] == 1


def test_nightly_report_is_checked():
    n = bench.run_nightly(fake_bot([]), [{"id": "d1", "messages": []}, {"id": "d2", "messages": []}])
    assert n["ok"] and abs(n["cost"] - 0.004) < 1e-9
