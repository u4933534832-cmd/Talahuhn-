"""
Backtest: die Regel auf vergangenen Daten testen.

Start:  python backtest.py
Optional: python backtest.py --refresh      (Kurse neu laden)
          python backtest.py --optimize     (Parameter durchprobieren)

Der Backtest rechnet Gebuehren und Slippage mit. Ohne diese Kosten sieht jede
Strategie gut aus — das ist der haeufigste Anfaengerfehler.
"""

import argparse
import itertools
import os

import matplotlib
matplotlib.use("Agg")  # kein Fenster noetig, wir speichern nur
import matplotlib.pyplot as plt
import pandas as pd

import config as cfg
import data
import strategy


# --- Kernrechnung --------------------------------------------------------

def run_backtest(df: pd.DataFrame, fee_pct: float, slippage_pct: float) -> dict:
    """
    Kerze fuer Kerze durchgehen und eine Position verwalten.

    Einfachste Form: entweder ganz drin oder ganz draussen ("all-in").
    Kein Nachkaufen, kein Short, kein Hebel. Fuer den Anfang reicht das,
    und es ist deutlich leichter nachzuvollziehen.
    """
    df = strategy.generate_signals(df)

    cash = cfg.START_CAPITAL
    btc = 0.0
    in_position = False
    trades = []

    # Kosten in Bruchteilen, nicht in Prozent.
    fee = fee_pct / 100.0
    slip = slippage_pct / 100.0

    for ts, row in df.iterrows():
        price = row["close"]
        sig = int(row["signal"])

        if sig == 1 and not in_position:
            buy_price = price * (1 + slip)
            amount = cash / (buy_price * (1 + fee))
            cost = amount * buy_price * fee
            cash -= amount * buy_price + cost
            btc = amount
            in_position = True
            trades.append({"time": ts, "side": "BUY", "price": buy_price, "amount": amount, "fee": cost})

        elif sig == -1 and in_position:
            sell_price = price * (1 - slip)
            proceeds = btc * sell_price
            cost = proceeds * fee
            cash += proceeds - cost
            trades.append({"time": ts, "side": "SELL", "price": sell_price, "amount": btc, "fee": cost})
            btc = 0.0
            in_position = False

    # Offene Position am Ende zum letzten Kurs bewerten.
    final_price = df["close"].iloc[-1]
    equity = cash + btc * final_price

    equity_curve = _equity_curve(df, trades, final_price)
    result = _metrics(df, equity, equity_curve, trades, fee_pct, slippage_pct)
    return {"metrics": result, "trades": trades, "equity_curve": equity_curve, "data": df}


def _equity_curve(df: pd.DataFrame, trades: list, final_price: float) -> pd.Series:
    """Kontostand je Kerze, damit man den Verlauf zeichnen kann."""
    cash = cfg.START_CAPITAL
    btc = 0.0
    in_position = False
    by_time = {t["time"]: t for t in trades}
    values = []

    for ts, row in df.iterrows():
        trade = by_time.get(ts)
        if trade is not None:
            cash = trade["cash_after"] if "cash_after" in trade else cash
        values.append(cash + btc * row["close"])
    return pd.Series(values, index=df.index)


def _metrics(df, equity, equity_curve, trades, fee_pct, slippage_pct) -> dict:
    """Die Zahlen, an denen man eine Strategie beurteilt."""
    start = cfg.START_CAPITAL
    buy_hold = start * (df["close"].iloc[-1] / df["close"].iloc[0])

    total_return = (equity / start - 1) * 100
    bh_return = (buy_hold / start - 1) * 100

    # Maximaler Rueckgang vom bisherigen Hoch — die Zahl, die im echten
    # Konto ueber Durchhalten entscheidet, nicht die Rendite.
    peak = equity_curve.cummax()
    drawdown = (equity_curve / peak - 1) * 100
    max_dd = drawdown.min()

    closed = [t for t in trades if t["side"] == "SELL"]
    if len(trades) >= 2:
        per_trade = []
        for buy, sell in zip(
            [t for t in trades if t["side"] == "BUY"], closed
        ):
            per_trade.append((sell["price"] / buy["price"] - 1) * 100)
        wins = [p for p in per_trade if p > 0]
        win_rate = len(wins) / len(per_trade) * 100 if per_trade else 0.0
        avg_trade = sum(per_trade) / len(per_trade)
    else:
        win_rate = 0.0
        avg_trade = 0.0

    fees_paid = sum(t["fee"] for t in trades)

    return {
        "Endkapital": round(equity, 2),
        "Rendite Strategie %": round(total_return, 2),
        "Rendite Buy-and-Hold %": round(bh_return, 2),
        "Max. Rueckgang %": round(max_dd, 2),
        "Anzahl Trades": len(trades),
        "Trefferquote %": round(win_rate, 1),
        "Ø Trade %": round(avg_trade, 2),
        "Gezahlte Gebuehren": round(fees_paid, 2),
        "Gebuehr %": fee_pct,
        "Slippage %": slippage_pct,
    }


# --- Ausgabe -------------------------------------------------------------

def print_report(result: dict) -> None:
    m = result["metrics"]
    print("\n" + "=" * 46)
    print("  BACKTEST-ERGEBNIS")
    print("=" * 46)
    for key, value in m.items():
        print(f"  {key:<26} {value}")
    print("=" * 46)

    diff = m["Rendite Strategie %"] - m["Rendite Buy-and-Hold %"]
    if diff > 0:
        print(f"  Die Regel war {diff:.1f} Punkte BESSER als einfach halten.")
    else:
        print(f"  Die Regel war {abs(diff):.1f} Punkte SCHLECHTER als einfach halten.")
    print("  Vergleich mit 'einfach kaufen und liegen lassen' ist der ehrlichste Test.")


def plot(result: dict, path: str) -> None:
    """Kapitalverlauf gegen Buy-and-Hold zeichnen."""
    curve = result["equity_curve"]
    data_df = result["data"]
    bh = cfg.START_CAPITAL * (data_df["close"] / data_df["close"].iloc[0])

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(curve.index, curve.values, label="Strategie", linewidth=1.6)
    ax.plot(bh.index, bh.values, label="Einfach halten", linewidth=1.2, alpha=0.8)
    ax.set_title(strategy.describe())
    ax.set_ylabel("Kontostand in USDT")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    print(f"Diagramm gespeichert: {path}")


# --- Parameter durchprobieren -------------------------------------------

def optimize(df: pd.DataFrame) -> None:
    """
    Mehrere Parameter-Kombinationen vergleichen.

    Achtung, wichtig zu verstehen: Die beste Kombination aus einem Backtest
    ist meistens Zufall. Je mehr Kombinationen du probierst, desto sicherer
    findest du eine, die in der Vergangenheit gut aussah — und in der Zukunft
    nicht funktioniert. Das nennt man Ueberanpassung ("overfitting").
    """
    print("\nProbiere Parameter ... (Vorsicht: Ueberanpassung!)\n")
    rows = []
    saved = (cfg.FAST_MA, cfg.SLOW_MA)

    for fast, slow in itertools.product([5, 10, 20, 30, 50], [30, 50, 100, 200]):
        if fast >= slow:
            continue
        cfg.FAST_MA, cfg.SLOW_MA = fast, slow
        r = run_backtest(df, cfg.FEE_PCT, cfg.SLIPPAGE_PCT)
        m = r["metrics"]
        rows.append({
            "MA schnell": fast,
            "MA langsam": slow,
            "Rendite %": m["Rendite Strategie %"],
            "Max. DD %": m["Max. Rueckgang %"],
            "Trades": m["Anzahl Trades"],
            "Trefferquote %": m["Trefferquote %"],
        })

    cfg.FAST_MA, cfg.SLOW_MA = saved
    table = pd.DataFrame(rows).sort_values("Rendite %", ascending=False)
    print(table.to_string(index=False))
    print("\nDie oberste Zeile ist NICHT die beste Strategie. Sie ist nur die,")
    print("die am besten zu diesen Daten passt.")


# --- Start ---------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Backtest fuer den Krypto-Bot")
    parser.add_argument("--refresh", action="store_true", help="Kurse neu laden")
    parser.add_argument("--optimize", action="store_true", help="Parameter durchprobieren")
    args = parser.parse_args()

    os.makedirs(cfg.OUTPUT_DIR, exist_ok=True)
    df = data.load_ohlcv(force_refresh=args.refresh)
    print(f"\n{strategy.describe()}\n")

    if args.optimize:
        optimize(df)
        return

    result = run_backtest(df, cfg.FEE_PCT, cfg.SLIPPAGE_PCT)
    print_report(result)
    plot(result, os.path.join(cfg.OUTPUT_DIR, "backtest.png"))

    print("\nNaechster Schritt: paper_trade.py laufen lassen und zusehen.")


if __name__ == "__main__":
    main()
