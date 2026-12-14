"""Market data via yfinance. Kept behind one function so the source is swappable."""
import datetime as dt

import yfinance as yf


def get_close_on_or_after(ticker, day):
    """First available (unadjusted) close on or after `day`, or None if not available yet."""
    hist = yf.Ticker(ticker).history(start=day, end=day + dt.timedelta(days=10),
                                     auto_adjust=False)
    if hist.empty:
        return None
    return float(hist["Close"].iloc[0])


def get_quote(ticker, lookback_years=5):
    t = yf.Ticker(ticker)
    hist = t.history(period=f"{lookback_years}y", auto_adjust=True)
    if hist.empty:
        raise ValueError(f"no price data for {ticker}")
    closes = [float(c) for c in hist["Close"].tolist()]
    price = closes[-1]
    prev_close = closes[-2] if len(closes) > 1 else None
    info = {}
    try:
        info = t.info or {}
    except Exception:
        pass  # fundamentals are optional; price signals still work
    try:
        headlines = [n.get("content", {}).get("title") or n.get("title")
                     for n in (t.news or [])[:5]]
    except Exception:
        headlines = []
    return {
        "ticker": ticker,
        "price": price,
        "prev_close": prev_close,
        "history": closes,
        "forward_pe": info.get("forwardPE"),
        "as_of": str(hist.index[-1].date()),
        "headlines": [h for h in headlines if h],
    }
