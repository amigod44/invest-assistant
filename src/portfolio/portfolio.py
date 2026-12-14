"""Holdings and P/L. Manual holdings.yaml in Phase 1."""
import yaml


def load_holdings(path):
    with open(path) as f:
        data = yaml.safe_load(f) or {}
    return {"cash": data.get("cash", 0),
            "positions": {p["ticker"]: p for p in (data.get("positions") or [])}}


def summarize(holdings, prices):
    rows, invested = [], 0.0
    for tkr, p in holdings["positions"].items():
        px = prices.get(tkr)
        if px is None:
            continue
        value = p["shares"] * px
        cost = p["shares"] * p["cost_basis"]
        invested += value
        rows.append({"ticker": tkr, "shares": p["shares"], "value": round(value, 2),
                     "pl": round(value - cost, 2),
                     "pl_pct": round((value - cost) / cost * 100, 1) if cost else None})
    total = invested + holdings["cash"]
    for r in rows:
        r["alloc_pct"] = round(r["value"] / total * 100, 1) if total else None
    return {"rows": rows, "cash": holdings["cash"], "total": round(total, 2)}
