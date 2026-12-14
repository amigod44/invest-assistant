"""Pure signal functions. No network, no I/O, so they are easy to test."""
from dataclasses import dataclass


@dataclass
class Signal:
    ticker: str
    kind: str       # buy_zone | drop | take_profit | cheap | stretched
    message: str


def price_vs_buy_level(ticker, price, buy_below):
    if buy_below is not None and price <= buy_below:
        return Signal(ticker, "buy_zone",
                      f"{ticker} ${price:.2f} is at/below your buy level ${buy_below:.2f}")
    return None


def drop_signal(ticker, price, prev_close, drop_alert_pct):
    if not prev_close:
        return None
    chg = (price - prev_close) / prev_close * 100
    if chg <= -drop_alert_pct:
        return Signal(ticker, "drop",
                      f"{ticker} fell {chg:.1f}% today (${prev_close:.2f} -> ${price:.2f})")
    return None


def take_profit_signal(ticker, price, cost_basis, take_profit_pct):
    if not cost_basis:
        return None
    gain = (price - cost_basis) / cost_basis * 100
    if gain >= take_profit_pct:
        return Signal(ticker, "take_profit",
                      f"{ticker} is up {gain:.1f}% vs cost ${cost_basis:.2f}; "
                      f"target was {take_profit_pct}%")
    return None


def range_percentile(price, history):
    """Where price sits within the historical closes, 0-100."""
    closes = [c for c in history if c is not None]
    if len(closes) < 2:
        return None
    below = sum(1 for c in closes if c <= price)
    return below / len(closes) * 100


def valuation_signals(ticker, price, history, forward_pe, cfg):
    out = []
    pct = range_percentile(price, history)
    if pct is not None:
        if pct <= cfg["cheap_percentile"]:
            out.append(Signal(ticker, "cheap",
                              f"{ticker} is in the bottom {pct:.0f}% of its "
                              f"{cfg['lookback_years']}-yr price range"))
        elif pct >= cfg["stretched_percentile"]:
            out.append(Signal(ticker, "stretched",
                              f"{ticker} is in the top {100 - pct:.0f}% of its "
                              f"{cfg['lookback_years']}-yr price range (bubble-risk flag)"))
    if forward_pe is not None and forward_pe >= cfg["stretched_forward_pe"]:
        out.append(Signal(ticker, "stretched",
                          f"{ticker} forward P/E {forward_pe:.1f} >= "
                          f"{cfg['stretched_forward_pe']} (bubble-risk flag)"))
    return out


def position_size(capital, price, max_position_pct, stop_loss_pct, fractional=False):
    """Max shares under the position cap, and the dollar loss if the stop hits.

    fractional=True sizes by dollars (rounded down to 4 decimal shares), for brokers
    that sell fractional shares. False uses whole shares only.
    """
    budget = capital * max_position_pct / 100
    if price <= 0:
        shares = 0
    elif fractional:
        shares = int(budget / price * 10000) / 10000
    else:
        shares = int(budget // price)
    cost = shares * price
    max_loss = cost * stop_loss_pct / 100
    return {"shares": shares, "cost": round(cost, 2),
            "stop_price": round(price * (1 - stop_loss_pct / 100), 2),
            "max_loss": round(max_loss, 2)}


def evaluate(ticker, quote, rule, holding, cfg):
    """Run every signal for one ticker. quote: dict(price, prev_close, history, forward_pe)."""
    sigs = [
        price_vs_buy_level(ticker, quote["price"], rule.get("buy_below")),
        drop_signal(ticker, quote["price"], quote.get("prev_close"), rule["drop_alert_pct"]),
    ]
    if holding:
        sigs.append(take_profit_signal(ticker, quote["price"], holding.get("cost_basis"),
                                       rule["take_profit_pct"]))
    sigs.extend(valuation_signals(ticker, quote["price"], quote.get("history", []),
                                  quote.get("forward_pe"), cfg["valuation"]))
    return [s for s in sigs if s]
