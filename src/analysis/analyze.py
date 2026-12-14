"""LLM turns already-computed signals into a short thesis. It never decides whether to alert."""
import os

PROMPT = """You are a cautious investing research assistant for an aggressive $500 account (1-3 yr horizon).
Use ONLY the data below. Do not invent prices, earnings, or news. If the data is thin, say so.

Ticker: {ticker}   Price: ${price:.2f}   Data as of: {as_of}
Signals fired:
{signals}
Recent headlines:
{headlines}
Sizing under the position cap: {sizing}

In under 90 words: (1) what the signals suggest, (2) the main risk, (3) a suggested entry/exit/stop
consistent with the sizing line. End with: "Your call, not advice." """


def explain(quote, signals, sizing, cfg):
    """Returns a thesis string. Falls back to plain text if disabled or no API key."""
    plain = "; ".join(s.message for s in signals)
    if not cfg["analysis"]["enabled"] or not os.environ.get("ANTHROPIC_API_KEY"):
        return plain
    try:
        import anthropic
        client = anthropic.Anthropic()
        msg = client.messages.create(
            model=cfg["analysis"]["model"],
            max_tokens=300,
            messages=[{"role": "user", "content": PROMPT.format(
                ticker=quote["ticker"], price=quote["price"], as_of=quote["as_of"],
                signals="\n".join(f"- {s.message}" for s in signals),
                headlines="\n".join(f"- {h}" for h in quote["headlines"]) or "- (none)",
                sizing=sizing)}],
        )
        return msg.content[0].text.strip()
    except Exception as e:
        return f"{plain}\n(LLM analysis unavailable: {e})"
