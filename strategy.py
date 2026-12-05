"""
Die Handelsregel.

Der ganze Bot ist im Kern diese eine Datei. Alles andere ist Infrastruktur.
Hier entscheidet sich, ob deine Idee etwas taugt — und genau hier sollst du
experimentieren.

Die Beispielregel ist absichtlich simpel und bekannt ("Golden Cross"):
    Kaufen,  wenn der schnelle Durchschnitt den langsamen von unten kreuzt.
    Verkaufen, wenn er ihn von oben kreuzt.

Sie ist ein LEHRBEISPIEL, kein profitables System. Pruefe selbst, was sie
nach Gebuehren uebrig laesst.
"""

import pandas as pd

import config as cfg


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Berechnete Spalten an die Kurstabelle haengen."""
    out = df.copy()
    out["ma_fast"] = out["close"].rolling(cfg.FAST_MA).mean()
    out["ma_slow"] = out["close"].rolling(cfg.SLOW_MA).mean()
    return out


def generate_signals(df: pd.DataFrame) -> pd.DataFrame:
    """
    Signaltabelle erzeugen.

    Spalte `signal`:
        1  = jetzt kaufen
       -1  = jetzt verkaufen
        0  = nichts tun

    Wichtig: Wir schauen nur auf abgeschlossene Kerzen. Deshalb wird `shift(1)`
    benutzt — die Entscheidung fuer Kerze t beruht nur auf Daten bis t-1.
    Ohne diesen einen Aufruf waere der Backtest geschwindigkeitsschwindel
    ("Lookahead"), und das Ergebnis waere wertlos.
    """
    out = add_indicators(df)

    fast_above = out["ma_fast"] > out["ma_slow"]
    # Kreuzung von unten nach oben
    cross_up = fast_above & (~fast_above.shift(1).fillna(False))
    cross_down = (~fast_above) & (fast_above.shift(1).fillna(False))

    out["signal"] = 0
    out.loc[cross_up, "signal"] = 1
    out.loc[cross_down, "signal"] = -1

    # Entscheidung erst auf der naechsten Kerze ausfuehren.
    out["signal"] = out["signal"].shift(1).fillna(0)

    # Die ersten Kerzen haben noch keinen langsamen Durchschnitt.
    out.loc[out["ma_slow"].isna(), "signal"] = 0
    return out


def describe() -> str:
    """Kurzbeschreibung fuer die Ausgabe."""
    return (
        f"Regel: MA({cfg.FAST_MA}) kreuzt MA({cfg.SLOW_MA}) auf {cfg.SYMBOL} "
        f"({cfg.TIMEFRAME})"
    )
