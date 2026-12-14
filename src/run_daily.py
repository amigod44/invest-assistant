"""Daily run: fetch, evaluate signals, explain, notify.   python src/run_daily.py [--dry-run]"""
import argparse
import os
import sys

import yaml

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from analysis.analyze import explain  # noqa: E402
from data.market import get_quote  # noqa: E402
from journal.alert_log import log_alerts  # noqa: E402
from notify.notify import send  # noqa: E402
from portfolio.portfolio import load_holdings, summarize  # noqa: E402
from signals.signals import evaluate, position_size, range_percentile  # noqa: E402

LOG_PATH = os.path.join(ROOT, "state", "alert_log.csv")


def run(dry_run=False):
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config.yaml")))
    holdings = load_holdings(os.path.join(ROOT, "holdings.yaml"))
    capital = cfg["profile"]["starting_capital"]
    blocks, prices, errors, log_rows = [], {}, [], []

    for rule in cfg["watchlist"]:
        tkr = rule["ticker"]
        try:
            q = get_quote(tkr, cfg["valuation"]["lookback_years"])
        except Exception as e:
            errors.append(f"{tkr}: {e}")
            continue
        prices[tkr] = q["price"]
        sigs = evaluate(tkr, q, rule, holdings["positions"].get(tkr), cfg)
        if not sigs:
            continue
        sizing = position_size(capital, q["price"], cfg["risk"]["max_position_pct"],
                               cfg["risk"]["stop_loss_pct"],
                               cfg["risk"].get("fractional", True))
        blocks.append(f"*{tkr}* ${q['price']:.2f} (as of {q['as_of']})\n"
                      f"{explain(q, sigs, sizing, cfg)}\n"
                      f"Sizing: up to {sizing['shares']} sh (${sizing['cost']}), "
                      f"stop ${sizing['stop_price']}, max loss ${sizing['max_loss']}")
        rng = range_percentile(q["price"], q["history"])
        for s in sigs:
            log_rows.append({
                "as_of": q["as_of"], "ticker": tkr, "signal": s.kind,
                "price": round(q["price"], 2),
                "prev_close": round(q["prev_close"], 2) if q["prev_close"] else "",
                "range_pct": round(rng) if rng is not None else "",
                "forward_pe": round(q["forward_pe"], 1) if q["forward_pe"] else "",
                "shares": sizing["shares"], "cost": sizing["cost"],
                "stop_price": sizing["stop_price"], "max_loss": sizing["max_loss"],
                "message": s.message,
            })

    port = summarize(holdings, prices)
    header = f"Daily check: {len(blocks)} alert(s). Portfolio ${port['total']} (cash ${port['cash']})"
    parts = [header] + blocks
    if errors:
        parts.append("Data errors: " + "; ".join(errors))
    parts.append(cfg["disclaimer"])
    text = "\n\n".join(parts)

    channel = "stdout" if dry_run else cfg["notify"]["channel"]
    send(text, channel)
    if log_rows and not dry_run:
        try:
            log_alerts(LOG_PATH, log_rows)
        except Exception as e:   # logging must never stop the alert from being sent
            print(f"[log] could not write alert log: {e}", file=sys.stderr)
    return text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="print only, never send")
    run(ap.parse_args().dry_run)
