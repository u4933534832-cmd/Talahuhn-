"""
Paper-Trading: dieselbe Regel live, aber mit Spielgeld.

Start: python paper_trade.py

Dieses Skript holt aktuelle Kurse und zeigt an, was der Bot JETZT tun wuerde.
Es sendet KEINE Order. Das ist Absicht: Erst wenn du Wochen im Paper-Modus
zugesehen hast, weisst du, ob die Regel sich in der Wirklichkeit so verhaelt
wie im Backtest.

Warum das wichtig ist: Im Backtest kaufst du zum Schlusskurs der Kerze.
In der Realitaet kommt die Kerze erst in Bewegung, die Order kann ausfallen,
der Kurs rutscht weg. All das sieht der Backtest nicht.
"""

import json
import os
import time
from datetime import datetime, timezone

import pandas as pd
import requests

import config as cfg
import strategy


STATE_FILE = "data/paper_state.json"
BASE_URL = "https://api.binance.com"


# --- Zustand -------------------------------------------------------------

def load_state() -> dict:
    """Kontostand und Position vom letzten Lauf wiederverwenden."""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    return {"cash": cfg.START_CAPITAL, "asset": 0.0, "in_position": False, "log": []}


def save_state(state: dict) -> None:
    os.makedirs("data", exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2)


# --- Live-Daten ----------------------------------------------------------

def recent_candles() -> pd.DataFrame:
    """
    Die letzten Kerzen holen.

    Wir brauchen genug fuer den langsamen Durchschnitt, deshalb
    SLOW_MA + 30 Kerzen.
    """
    need = cfg.SLOW_MA + 30
    symbol = cfg.SYMBOL.replace("/", "")
    resp = requests.get(
        f"{BASE_URL}/api/v3/klines",
        params={"symbol": symbol, "interval": cfg.TIMEFRAME, "limit": need},
        timeout=30,
    )
    resp.raise_for_status()

    rows = resp.json()
    df = pd.DataFrame(
        rows,
        columns=[
            "open_time", "open", "high", "low", "close", "volume",
            "close_time", "quote_volume", "trades",
            "taker_base", "taker_quote", "ignore",
        ],
    )
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col])
    df["timestamp"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    return df.set_index("timestamp").drop(columns=["open_time"])


# --- Schleife ------------------------------------------------------------

def tick(state: dict) -> None:
    """Einmal nachsehen, was zu tun waere."""
    df = recent_candles()
    df = strategy.generate_signals(df)

    last = df.iloc[-1]
    price = float(last["close"])
    sig = int(last["signal"])
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    fee = cfg.FEE_PCT / 100.0
    slip = cfg.SLIPPAGE_PCT / 100.0

    if sig == 1 and not state["in_position"]:
        buy_price = price * (1 + slip)
        amount = state["cash"] / (buy_price * (1 + fee))
        cost = amount * buy_price * fee
        state["cash"] -= amount * buy_price + cost
        state["asset"] = amount
        state["in_position"] = True
        entry = f"{now}  KAUF-SIGNAL  {amount:.6f} @ {buy_price:.2f} (Gebuehr {cost:.2f})"
        print(entry)
        state["log"].append(entry)

    elif sig == -1 and state["in_position"]:
        sell_price = price * (1 - slip)
        proceeds = state["asset"] * sell_price
        cost = proceeds * fee
        state["cash"] += proceeds - cost
        entry = f"{now}  VERKAUF-SIGNAL  {state['asset']:.6f} @ {sell_price:.2f} (Gebuehr {cost:.2f})"
        print(entry)
        state["log"].append(entry)
        state["asset"] = 0.0
        state["in_position"] = False

    else:
        print(f"{now}  kein Signal   {cfg.SYMBOL} = {price:.2f}")

    equity = state["cash"] + state["asset"] * price
    print(f"          Spielgeld-Konto: {equity:.2f} USDT")
    save_state(state)


def main() -> None:
    state = load_state()
    print("=" * 46)
    print("  PAPER TRADING — es wird KEINE Order gesendet")
    print("=" * 46)
    print(f"  {strategy.describe()}")
    print(f"  Konto: {state['cash']:.2f} USDT | Position: {'ja' if state['in_position'] else 'nein'}")
    print("=" * 46)

    while True:
        try:
            tick(state)
        except Exception as exc:  # Netzfehler duerfen die Schleife nicht killen
            print(f"Fehler in diesem Durchlauf: {exc}")
        # Eine Minute warten. Bei 1h-Kerzen wuerde auch seltener reichen.
        time.sleep(60)


if __name__ == "__main__":
    main()
