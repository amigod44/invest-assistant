"""Weekly run: full watchlist snapshot with valuation percentile and sizing.   python src/run_weekly.py [--dry-run]"""
import argparse
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from data.market import get_close_on_or_after, get_quote  # noqa: E402
from journal.alert_log import fill_outcomes  # noqa: E402
from notify.notify import send  # noqa: E402
from signals.signals import position_size, range_percentile  # noqa: E402

LOG_PATH = os.path.join(ROOT, "state", "alert_log.csv")


def run(dry_run=False):
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config.yaml")))
    capital = cfg["profile"]["starting_capital"]
    lines = ["Weekly watchlist snapshot"]
    for rule in cfg["watchlist"]:
        tkr = rule["ticker"]
        try:
            q = get_quote(tkr, cfg["valuation"]["lookback_years"])
        except Exception as e:
            lines.append(f"{tkr}: data error ({e})")
            continue
        pct = range_percentile(q["price"], q["history"])
        sz = position_size(capital, q["price"], cfg["risk"]["max_position_pct"],
                           cfg["risk"]["stop_loss_pct"],
                           cfg["risk"].get("fractional", True))
        pe = f"{q['forward_pe']:.1f}" if q["forward_pe"] else "n/a"
        lines.append(f"{tkr} ${q['price']:.2f} | 5y-range pct {pct:.0f} | fwd P/E {pe} | "
                     f"max {sz['shares']} sh, stop ${sz['stop_price']}, max loss ${sz['max_loss']}")
    lines.append(cfg["disclaimer"])
    text = "\n".join(lines)
    send(text, "stdout" if dry_run else cfg["notify"]["channel"])
    if not dry_run:
        try:
            fill_outcomes(LOG_PATH, get_close_on_or_after)
        except Exception as e:   # follow-ups are best effort; never block the weekly post
            print(f"[log] could not update alert outcomes: {e}", file=sys.stderr)
    return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    run(ap.parse_args().dry_run)
