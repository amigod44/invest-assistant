"""Alert log: one CSV row per fired signal, plus later price follow-ups for learning.

The CSV is plain text you can open in Numbers/Excel or analyze in R/SQL.
Columns decision/notes are for you to fill in by hand (your decision journal).
"""
import csv
import os
from datetime import date, datetime, timedelta

FIELDS = [
    "logged_at", "as_of", "ticker", "signal", "price", "prev_close", "range_pct",
    "forward_pe", "shares", "cost", "stop_price", "max_loss", "message",
    "decision", "notes",
    "price_1w", "chg_1w_pct", "price_4w", "chg_4w_pct", "price_12w", "chg_12w_pct",
]
HORIZONS = [("1w", 7), ("4w", 28), ("12w", 84)]


def _read(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _write(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)   # never leave a half-written log


def log_alerts(path, entries, now=None):
    """Append entries, skipping any already logged for the same data date, ticker, and signal.

    Returns how many rows were added. Re-running the same day adds nothing.
    """
    rows = _read(path)
    seen = {(r["as_of"], r["ticker"], r["signal"]) for r in rows}
    stamp = (now or datetime.now()).strftime("%Y-%m-%d %H:%M")
    added = 0
    for e in entries:
        key = (str(e["as_of"]), e["ticker"], e["signal"])
        if key in seen:
            continue
        seen.add(key)
        row = {k: e.get(k, "") for k in FIELDS}
        row["as_of"], row["logged_at"] = str(e["as_of"]), stamp
        rows.append(row)
        added += 1
    if added:
        _write(path, rows)
    return added


def fill_outcomes(path, price_fn, today=None):
    """Fill price/change columns once 1, 4, and 12 weeks have passed.

    price_fn(ticker, date) -> first available close on or after that date, or None.
    Leaves a cell blank if data isn't available yet. Returns number of cells filled.
    """
    today = today or date.today()
    rows = _read(path)
    filled = 0
    for r in rows:
        try:
            base = float(r["price"])
            start = date.fromisoformat(r["as_of"])
        except (ValueError, KeyError):
            continue
        for tag, days in HORIZONS:
            if r.get(f"price_{tag}"):
                continue
            target = start + timedelta(days=days)
            if target > today:
                continue
            px = price_fn(r["ticker"], target)
            if px is None:
                continue
            r[f"price_{tag}"] = f"{px:.2f}"
            r[f"chg_{tag}_pct"] = f"{(px - base) / base * 100:.2f}"
            filled += 1
    if filled:
        _write(path, rows)
    return filled
