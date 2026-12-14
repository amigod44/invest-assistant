import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from signals.signals import (  # noqa: E402
    drop_signal, evaluate, position_size, price_vs_buy_level, range_percentile,
    take_profit_signal, valuation_signals,
)

VAL = {"lookback_years": 5, "cheap_percentile": 20, "stretched_percentile": 90,
       "stretched_forward_pe": 45}


def test_buy_level_fires_at_and_below_not_above():
    assert price_vs_buy_level("X", 100, 100)
    assert price_vs_buy_level("X", 99, 100)
    assert price_vs_buy_level("X", 101, 100) is None
    assert price_vs_buy_level("X", 50, None) is None


def test_drop_threshold_boundary():
    assert drop_signal("X", 95, 100, 5)          # exactly -5%
    assert drop_signal("X", 95.01, 100, 5) is None
    assert drop_signal("X", 90, None, 5) is None


def test_take_profit_boundary():
    assert take_profit_signal("X", 115, 100, 15)
    assert take_profit_signal("X", 114.9, 100, 15) is None
    assert take_profit_signal("X", 200, 0, 15) is None


def test_range_percentile():
    hist = list(range(1, 101))
    assert range_percentile(100, hist) == 100
    assert range_percentile(10, hist) == 10
    assert range_percentile(5, [5]) is None


def test_valuation_cheap_stretched_and_pe():
    hist = list(range(1, 101))
    assert valuation_signals("X", 10, hist, None, VAL)[0].kind == "cheap"
    assert valuation_signals("X", 95, hist, None, VAL)[0].kind == "stretched"
    assert valuation_signals("X", 50, hist, 50.0, VAL)[0].kind == "stretched"
    assert valuation_signals("X", 50, hist, 20.0, VAL) == []


def test_position_size_respects_cap_and_stop():
    r = position_size(500, 30, 25, 15)   # $125 budget -> 4 shares
    assert r["shares"] == 4 and r["cost"] == 120
    assert r["stop_price"] == 25.5 and r["max_loss"] == 18.0
    assert position_size(500, 1000, 25, 15)["shares"] == 0   # can't afford one share


def test_position_size_fractional():
    r = position_size(500, 427.03, 100, 15, fractional=True)
    assert r["shares"] == 1.1708            # rounded down to 4 decimals
    assert r["cost"] <= 500
    assert r["max_loss"] == round(r["cost"] * 0.15, 2)
    assert position_size(500, 1000, 25, 15, fractional=True)["shares"] == 0.125


def test_evaluate_combines_signals():
    cfg = {"valuation": VAL}
    rule = {"buy_below": 100, "drop_alert_pct": 5, "take_profit_pct": 15}
    quote = {"price": 90, "prev_close": 100, "history": list(range(1, 101)), "forward_pe": None}
    kinds = {s.kind for s in evaluate("X", quote, rule, None, cfg)}
    assert {"buy_zone", "drop"} <= kinds
