import csv
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import run_daily  # noqa: E402


def fake_quote(ticker, years=5):
    hist = [100.0] * 50 + [90.0]
    return {"ticker": ticker, "price": 90.0, "prev_close": 100.0, "history": hist,
            "forward_pe": None, "as_of": "2026-12-11", "headlines": []}


def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(run_daily, "get_quote", fake_quote)
    sent = []
    monkeypatch.setattr(run_daily, "send", lambda text, channel: sent.append(text))
    monkeypatch.setattr(run_daily, "LOG_PATH", str(tmp_path / "alert_log.csv"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return sent


def test_real_run_sends_alert_and_logs_it(monkeypatch, tmp_path):
    sent = setup(monkeypatch, tmp_path)
    run_daily.run(dry_run=False)
    assert sent and "alert(s)" in sent[0]
    with open(tmp_path / "alert_log.csv", newline="") as f:
        rows = list(csv.DictReader(f))
    assert rows and {r["signal"] for r in rows} >= {"drop"}
    assert rows[0]["price"] == "90.0" and rows[0]["as_of"] == "2026-12-11"
    assert rows[0]["stop_price"] != "" and rows[0]["decision"] == ""


def test_dry_run_does_not_log(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    run_daily.run(dry_run=True)
    assert not (tmp_path / "alert_log.csv").exists()


def test_log_failure_does_not_block_alert(monkeypatch, tmp_path):
    sent = setup(monkeypatch, tmp_path)

    def boom(path, rows):
        raise OSError("disk full")

    monkeypatch.setattr(run_daily, "log_alerts", boom)
    run_daily.run(dry_run=False)
    assert sent   # alert was still sent
