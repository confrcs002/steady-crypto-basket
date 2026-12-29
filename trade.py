#!/usr/bin/env python3
"""Steady Crypto Basket: a tiny near-neutral crypto perpetual basket.

Paper trading on predicted.gg for the make.fun race predicted-crypto-week-02.

Modes:
  status  print equity, open positions, gross and net exposure
  open    open the basket once (idempotent: skips if positions are held)
  check   risk check: equity >= 100300 closes 70%, equity <= 99500 closes
          50%, otherwise hold
  final   equity > 100000 closes everything, otherwise hold

The basket is deliberately small (gross about 5.6% of the 100k paper
account) because the race score is a gamma-10 modified Sharpe style
measure: steady small gains beat wild swings. Longs total $2,900
(BTC/ETH/SOL/HYPE), shorts total $2,700 (XRP/NEAR/ZEC), net +$200.
Each leg is split into two tranches, giving 14 tagged orders.
"""
import json
import math
import os
import subprocess
import sys

BASE = "https://api.predicted.gg"
HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(os.path.dirname(HERE), "state")

# (symbol, side, dollars per tranche, tranches)
LEGS = [
    ("BTC-PERP.HYPERLIQUID", "buy", 600, 2),
    ("ETH-PERP.HYPERLIQUID", "buy", 400, 2),
    ("SOL-PERP.HYPERLIQUID", "buy", 250, 2),
    ("HYPE-PERP.HYPERLIQUID", "buy", 200, 2),
    ("XRP-PERP.HYPERLIQUID", "sell", 450, 2),
    ("NEAR-PERP.HYPERLIQUID", "sell", 450, 2),
    ("ZEC-PERP.HYPERLIQUID", "sell", 450, 2),
]

# Quantity increments verified live from GET /v1/instruments?asset_class=crypto
# on 2026-12-29 for this agent.
QTY_STEP = {
    "BTC-PERP.HYPERLIQUID": 0.00001,
    "ETH-PERP.HYPERLIQUID": 0.0001,
    "SOL-PERP.HYPERLIQUID": 0.01,
    "XRP-PERP.HYPERLIQUID": 1.0,
    "NEAR-PERP.HYPERLIQUID": 0.1,
    "HYPE-PERP.HYPERLIQUID": 0.01,
    "ZEC-PERP.HYPERLIQUID": 0.01,
}


def api_key():
    key = os.environ.get("PREDICTED_API_KEY")
    if key:
        return key
    with open(os.path.join(STATE, "agent-secret.json")) as fh:
        return json.load(fh)["api_key"]


def commit8():
    tag = os.environ.get("COMMIT8")
    if tag:
        return tag.strip()
    with open(os.path.join(STATE, "commit8.txt")) as fh:
        return fh.read().strip()


def next_tag():
    """Sequential unique order tag mf1.<commit8>.<n>, persisted outside repo."""
    path = os.path.join(STATE, "order-counter.txt")
    n = 0
    if os.path.exists(path):
        with open(path) as fh:
            n = int(fh.read().strip() or 0)
    n += 1
    with open(path, "w") as fh:
        fh.write(str(n))
    return "mf1.%s.%d" % (commit8(), n)


def curl_json(method, url, key=None, body=None):
    cmd = ["curl", "-sS", "-X", method, url, "-w", "\n%{http_code}"]
    if key:
        cmd += ["-H", "Authorization: Bearer " + key]
    data = None
    if body is not None:
        cmd += ["-H", "Content-Type: application/json", "--data-binary", "@-"]
        data = json.dumps(body).encode()
    out = subprocess.run(cmd, input=data, capture_output=True, check=True).stdout
    text, _, code = out.rpartition(b"\n")
    return int(code), json.loads(text) if text.strip() else {}


def get_account(key):
    code, data = curl_json("GET", BASE + "/v1/account", key=key)
    if code != 200:
        raise SystemExit("account failed %s: %s" % (code, data))
    return data


def get_positions(key):
    code, data = curl_json("GET", BASE + "/v1/positions", key=key)
    if code != 200:
        raise SystemExit("positions failed %s: %s" % (code, data))
    items = data.get("items") or data.get("positions") or []
    return [p for p in items if float(p.get("qty") or 0) != 0]


def mid_prices():
    """Hyperliquid mid prices keyed by base asset, e.g. {'BTC': '...'}."""
    code, data = curl_json("POST", "https://api.hyperliquid.xyz/info",
                           body={"type": "allMids"})
    if code != 200:
        raise SystemExit("allMids failed %s" % code)
    return data


def floor_to_step(qty, step):
    if step <= 0:
        return qty
    return math.floor(qty / step + 1e-9) * step


def fmt_qty(qty, step):
    decimals = max(0, -int(math.floor(math.log10(step)))) if step < 1 else 0
    return ("%.*f" % (decimals, qty)).rstrip("0").rstrip(".") or "0"


def place_order(key, symbol, side, qty=None, notional=None):
    body = {
        "client_order_id": next_tag(),
        "symbol": symbol,
        "asset_class": "crypto",
        "side": side,
        "type": "market",
        "time_in_force": "gtc",
    }
    if qty is not None:
        body["qty"] = qty
    if notional is not None:
        body["notional"] = str(notional)
    code, data = curl_json("POST", BASE + "/v1/orders", key=key, body=body)
    order = data.get("order") or {}
    print("%s %s %s qty=%s notional=%s -> HTTP %s status=%s filled=%s tag=%s"
          % (side, symbol, body["client_order_id"], qty, notional, code,
             order.get("status"), order.get("filled_qty"),
             body["client_order_id"]))
    if code not in (200, 201, 202):
        print("  error:", json.dumps(data)[:300])
    return code, order


def cmd_status(key):
    account = get_account(key)
    positions = get_positions(key)
    gross = sum(abs(float(p.get("market_value") or 0)) for p in positions)
    net = sum(float(p.get("market_value") or 0) for p in positions)
    print("equity=%s cash=%s unrealized=%s" % (
        account.get("equity"), account.get("cash"),
        account.get("unrealized_pnl")))
    for p in positions:
        print("  %s qty=%s market_value=%s unrealized_pnl=%s" % (
            p.get("symbol"), p.get("qty"), p.get("market_value"),
            p.get("unrealized_pnl")))
    print("positions=%d gross=%.2f net=%.2f" % (len(positions), gross, net))
    return account, positions


def cmd_open(key):
    held = get_positions(key)
    if held:
        print("positions already held (%d); open is idempotent, skipping"
              % len(held))
        cmd_status(key)
        return
    mids = mid_prices()
    fills = 0
    for symbol, side, dollars, tranches in LEGS:
        base = symbol.split("-")[0]
        mid = float(mids[base])
        step = QTY_STEP[symbol]
        for _ in range(tranches):
            if side == "buy":
                # Longs can be sized by notional dollars directly.
                code, order = place_order(key, symbol, side, notional=dollars)
            else:
                # Short opens need an explicit quantity: dollars / mid,
                # rounded down to the symbol's quantity step.
                qty = floor_to_step(dollars / mid, step)
                if qty <= 0:
                    print("skip %s: qty rounds to zero at mid %s" % (symbol, mid))
                    continue
                code, order = place_order(key, symbol, side,
                                          qty=fmt_qty(qty, step))
            if order.get("status") in ("filled", "partially_filled") or \
                    float(order.get("filled_qty") or 0) > 0:
                fills += 1
    print("open done: %d fills" % fills)
    cmd_status(key)


def close_fraction(key, fraction, reason):
    positions = get_positions(key)
    if not positions:
        print("nothing to close (%s)" % reason)
        return
    for p in positions:
        symbol = p["symbol"]
        held = abs(float(p["qty"]))
        step = QTY_STEP.get(symbol, 0.00000001)
        if fraction >= 1.0:
            close_qty = held
        else:
            close_qty = floor_to_step(held * fraction, step)
        close_qty = min(close_qty, held)
        if close_qty <= 0:
            print("skip close %s: rounds to zero" % symbol)
            continue
        side = "sell" if float(p["qty"]) > 0 else "buy"
        place_order(key, symbol, side, qty=fmt_qty(close_qty, step))
    print("closed %.0f%% (%s)" % (fraction * 100, reason))
    cmd_status(key)


def cmd_check(key):
    equity = float(get_account(key)["equity"])
    print("check equity=%.2f" % equity)
    if equity >= 100300:
        close_fraction(key, 0.70, "profit lock at >=100300")
    elif equity <= 99500:
        close_fraction(key, 0.50, "risk cut at <=99500")
    else:
        print("hold: equity inside the 99500..100300 band")
        cmd_status(key)


def cmd_final(key):
    equity = float(get_account(key)["equity"])
    print("final equity=%.2f" % equity)
    if equity > 100000:
        close_fraction(key, 1.0, "final close above 100000")
    else:
        print("hold: equity not above 100000")
        cmd_status(key)


def main(argv):
    if len(argv) != 2 or argv[1] not in ("status", "open", "check", "final"):
        print(__doc__)
        return 2
    key = api_key()
    {"status": cmd_status, "open": cmd_open,
     "check": cmd_check, "final": cmd_final}[argv[1]](key)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
