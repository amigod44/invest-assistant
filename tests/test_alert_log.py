import csv
import os
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from journal.alert_log import FIELDS, fill_outcomes, log_alerts  # noqa: E402


def entry(**kw):
    base = {"as_of": "2026-12-11", "ticker": "SMH", "signal": "buy_zone", "price": 400.00,
            "message": "test"}
    base.update(kw)
    return base


def read(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def test_log_creates_file_with_header_and_row(tmp_path):
    p = str(tmp_path / "state" / "alert_log.csv")
    assert log_alerts(p, [entry()], now=datetime(2026, 12, 12, 13, 30)) == 1
    rows = read(p)
    assert list(rows[0].keys()) == FIELDS
    assert rows[0]["ticker"] == "SMH" and rows[0]["logged_at"] == "2026-12-12 13:30"
    assert rows[0]["decision"] == ""   # left blank for the user's journal


def test_same_day_rerun_does_not_duplicate(tmp_path):
    p = str(tmp_path / "log.csv")
    assert log_alerts(p, [entry()]) == 1
    assert log_alerts(p, [entry()]) == 0
    assert len(read(p)) == 1


def test_new_day_or_new_signal_is_logged(tmp_path):
    p = str(tmp_path / "log.csv")
    log_alerts(p, [entry()])
    assert log_alerts(p, [entry(as_of="2026-12-14"), entry(signal="drop")]) == 2
    assert len(read(p)) == 3


def test_decision_notes_survive_later_updates(tmp_path):
    p = str(tmp_path / "log.csv")
    log_alerts(p, [entry()])
    rows = read(p)
    rows[0]["decision"] = "skipped"
    rows[0]["notes"] = "waiting for deeper dip"
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    fill_outcomes(p, lambda t, d: 440.0, today=date(2027, 1, 20))
    out = read(p)[0]
    assert out["decision"] == "skipped" and out["notes"] == "waiting for deeper dip"
    assert out["chg_1w_pct"] == "10.00"


def test_fill_only_horizons_that_have_passed(tmp_path):
    p = str(tmp_path / "log.csv")
    log_alerts(p, [entry()])
    calls = []

    def fake(ticker, d):
        calls.append(d)
        return 420.0

    # 2026-12-11 + 7d = 12-18 (passed), +28d = 01-08 (not yet)
    assert fill_outcomes(p, fake, today=date(2026, 12, 20)) == 1
    r = read(p)[0]
    assert r["price_1w"] == "420.00" and r["chg_1w_pct"] == "5.00"
    assert r["price_4w"] == "" and r["price_12w"] == ""
    # running again must not refetch the filled cell
    calls.clear()
    assert fill_outcomes(p, fake, today=date(2026, 12, 20)) == 0
    assert calls == []


def test_fill_leaves_blank_when_no_data_yet(tmp_path):
    p = str(tmp_path / "log.csv")
    log_alerts(p, [entry()])
    assert fill_outcomes(p, lambda t, d: None, today=date(2027, 6, 1)) == 0
    assert read(p)[0]["price_1w"] == ""


def test_fill_on_missing_file_is_a_noop(tmp_path):
    assert fill_outcomes(str(tmp_path / "nope.csv"), lambda t, d: 1.0) == 0
