#!/usr/bin/env python3
"""Steady Puppy Trend: diversified US equities momentum basket on predicted.gg.

Paper trading only. Strategy, designed for a five-session race scored on
risk-adjusted return (MPPM gamma=10) where paid places must beat cash:
- Deploy ~79% of equity across 11 liquid ETFs / mega-cap names with the
  strongest recent momentum, no single order above 12% of equity.
- Bank the day: flatten everything if the session is up >= +1.2% (lock a
  positive split) or down <= -1.0% (cap a bad split).
- Cut any single position down >= 2.5% from its average cost.
- Flatten before the close every session; no overnight gap risk, and the
  next session starts clean in cash.
- Every race order is tagged client_order_id mf1.<commit8>.<n>.

Run one tick per invocation (cron-friendly). State (order counter, session
start equity, banked flag) lives in a local JSON file next to the runner,
never in the repo. The API key comes from CT_API_KEY, the entered commit
from COMMIT_SHA; neither is ever committed.
"""
import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone

BASE = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
BASKET = {  # symbol -> target weight of equity
    "QQQ": 0.12, "SPY": 0.10, "SMH": 0.08, "XLK": 0.08, "META": 0.07,
    "AVGO": 0.07, "AMZN": 0.06, "GOOGL": 0.06, "NVDA": 0.06,
    "IWM": 0.05, "XLF": 0.04,
}
TAKE_PROFIT_DAY = 0.012
STOP_DAY = -0.010
STOP_POSITION = -0.025
STATE_PATH = os.environ.get("BOT_STATE", os.path.join(os.path.dirname(os.path.abspath(__file__)), "bot-state.json"))


def api(method, path, body=None):
    req = urllib.request.Request(
        BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": "Bearer " + os.environ["CT_API_KEY"],
                 "Content-Type": "application/json",
                 "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                               "(KHTML, like Gecko) Chrome/126 Safari/537.36"},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def quote(symbol):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=5m"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        j = json.load(r)
    return float(j["chart"]["result"][0]["meta"]["regularMarketPrice"])


def load_state():
    try:
        return json.load(open(STATE_PATH))
    except Exception:
        return {"counter": 0, "session": None, "start_equity": None, "banked": False}


def save_state(s):
    json.dump(s, open(STATE_PATH, "w"), indent=2)


def order(state, symbol, side, qty):
    state["counter"] += 1
    commit8 = os.environ["COMMIT_SHA"][:8]
    body = {
        "client_order_id": f"mf1.{commit8}.{state['counter']}",
        "symbol": symbol, "asset_class": "stock", "side": side,
        "qty": f"{qty:.6f}", "type": "market", "time_in_force": "day",
    }
    status, resp = api("POST", "/v1/orders", body)
    o = resp.get("order", resp)
    print(f"order {body['client_order_id']} {side} {symbol} qty={qty:.6f} "
          f"http={status} status={o.get('status')} filled={o.get('filled_qty')}")
    save_state(state)
    return resp


def positions():
    _, resp = api("GET", "/v1/positions")
    return [p for p in resp.get("items", []) if float(p.get("qty", 0)) != 0]


def flatten(state, why):
    for p in positions():
        qty = float(p["qty"])
        if qty > 0:
            order(state, p["symbol"], "sell", qty)
    print("flattened:", why)


def main():
    state = load_state()
    _, clock = api("GET", "/v1/clock")
    stock = next(c for c in clock["classes"] if c["asset_class"] == "stock")
    now = datetime.now(timezone.utc)
    if not stock.get("takes_market_orders"):
        print("market closed, next_open", stock.get("next_open"))
        return
    close = datetime.fromisoformat(stock["next_close"].replace("Z", "+00:00"))
    minutes_to_close = (close - now).total_seconds() / 60

    _, acct = api("GET", "/v1/account")
    equity = float(acct["equity"])
    session = close.date().isoformat()
    if state.get("session") != session:
        state.update(session=session, start_equity=equity, banked=False)
        save_state(state)
    day_ret = equity / state["start_equity"] - 1 if state["start_equity"] else 0.0
    pos = positions()
    print(f"session={session} equity={equity:.2f} day_ret={day_ret:+.4%} "
          f"positions={len(pos)} mins_to_close={minutes_to_close:.0f}")

    if pos and minutes_to_close <= 12:
        flatten(state, "before close")
        state["banked"] = True
        save_state(state)
        return
    if pos and (day_ret >= TAKE_PROFIT_DAY or day_ret <= STOP_DAY):
        flatten(state, f"day bank/stop at {day_ret:+.4%}")
        state["banked"] = True
        save_state(state)
        return
    # Per-position stop.
    for p in list(pos):
        avg = float(p.get("avg_cost") or p.get("average_price") or 0)
        if avg > 0:
            try:
                px = quote(p["symbol"])
            except Exception as e:
                print("quote fail", p["symbol"], e)
                continue
            if px / avg - 1 <= STOP_POSITION and float(p["qty"]) > 0:
                order(state, p["symbol"], "sell", float(p["qty"]))
    pos = positions()
    if not pos and not state["banked"] and minutes_to_close > 30:
        for symbol, weight in BASKET.items():
            try:
                px = quote(symbol)
            except Exception as e:
                print("quote fail", symbol, e)
                continue
            qty = equity * weight / px
            order(state, symbol, "buy", qty)
            time.sleep(0.3)
    save_state(state)


if __name__ == "__main__":
    sys.exit(main())
