"""
Kursdaten laden.

Wir holen die Kerzen ueber die oeffentliche API von Binance (der ccxt-Weg waere
spaeter elegant, aber diese Variante hat keine Abhaengigkeiten und du siehst
genau, was passiert).

Kursdaten werden lokal zwischengespeichert, damit du einen Backtest beliebig
 oft laufen lassen kannst, ohne das Netz zu belasten.
"""

import json
import os

import pandas as pd
import requests

import config as cfg


# Diese Boersen erlauben oeffentliche Kursabfragen ohne Schluessel.
BASE_URLS = {
    "binance": "https://api.binance.com",
    "binance_us": "https://api.binance.us",
}


def _cache_path() -> str:
    """Pfad der Zwischendatei fuer das aktuell eingestellte Symbol."""
    os.makedirs("data", exist_ok=True)
    safe = cfg.SYMBOL.replace("/", "_") + "_" + cfg.TIMEFRAME
    return os.path.join("data", f"{safe}.json")


def _fetch_from_binance() -> list:
    "kline/candlestick" liefert Kerzen als Listen.
    Der Endpunkt nimmt max. 1000 Kerzen pro Aufruf, deshalb seitenweise holen.
    base = BASE_URLS.get(cfg.EXCHANGE, BASE_URLS["binance"])
    symbol = cfg.SYMBOL.replace("/", "")

    rows = []
    end = None
    remaining = cfg.LIMIT

    while remaining > 0:
        batch = min(1000, remaining)
        params = {"symbol": symbol, "interval": cfg.TIMEFRAME, "limit": batch}
        if end is not None:
            params["endTime"] = end

        resp = requests.get(f"{base}/api/v3/klines", params=params, timeout=30)
        resp.raise_for_status()
        chunk = resp.json()
        if not chunk:
            break

        rows = chunk + rows
        end = chunk[0][0] - 1
        remaining -= len(chunk)

    if not rows:
        raise RuntimeError("Die Boerse hat keine Kerzen geliefert.")
    return rows


def _rows_to_frame(rows: list) -> pd.DataFrame:
    """Roh-Listen in eine Tabelle mit Datetime-Index verwandeln."""
    df = pd.DataFrame(
        rows,
        columns=[
            "open_time", "open", "high", "low", "close", "volume",
            "close_time", "quote_volume", "trades",
            "taker_base", "taker_quote", "ignore",
        ],
    )
    df = df[["open_time", "open", "high", "low", "close", "volume"]]

    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col])

    # Binance liefert Millisekunden. Der Index wird auf UTC gesetzt,
    # damit Zeitzonen spaeter keine Rolle spielen.
    df["timestamp"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    df = df.set_index("timestamp").drop(columns=["open_time"])
    return df.sort_index()


def load_ohlcv(force_refresh: bool = False) -> pd.DataFrame:
    """
    Kerzen laden und als DataFrame zurueckgeben.

    Spalten: open, high, low, close, volume
    Index:   Zeitstempel (UTC)
    """
    path = _cache_path()

    if not force_refresh and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            rows = json.load(fh)
        print(f"Daten aus dem Zwischenspeicher: {path}")
    else:
        print(f"Lade {cfg.LIMIT} x {cfg.TIMEFRAME}-Kerzen fuer {cfg.SYMBOL} ...")
        rows = _fetch_from_binance()
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(rows[-cfg.LIMIT:], fh)
        print(f"Zwischenspeicher geschrieben: {path}")

    df = _rows_to_frame(rows)
    print(f"{len(df)} Kerzen geladen, von {df.index[0]} bis {df.index[-1]}")
    return df


if __name__ == "__main__":
    frame = load_ohlcv(force_refresh=True)
    print(frame.tail())
