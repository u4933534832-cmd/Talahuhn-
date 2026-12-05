# Krypto Trading Bot — Startprojekt

Ein Gerüst zum Lernen: erst backtesten, dann Paper-Trading, erst danach echtes Geld.

## Wichtig zuerst

- **Das ist kein Gelddrucker.** Die meisten einfachen Strategien sind nach Gebühren und Spreads unrentabel.
- **Der Bot handelt nicht selbst.** Er folgt festen Regeln, die du vorher im Backtest geprüft hast.
- **Kein Live-Handel ohne Paper-Trading.** Der Live-Modus ist im Code absichtlich blockiert.
- **Niemals API-Keys in den Code schreiben.** Sie gehören in eine `.env`-Datei.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Reihenfolge zum Lernen

1. `python backtest.py` — Strategie auf historischen Daten testen
2. `python paper_trade.py` — dieselbe Logik live mit Spielgeld beobachten
3. `python backtest.py --optimize` — Parameter durchprobieren (Vorsicht: Überanpassung)

## Dateien

| Datei | Zweck |
|---|---|
| `config.py` | Symbol, Zeiteinheit, Strategie-Parameter, Gebühren |
| `data.py` | Kursdaten laden und zwischenspeichern |
| `strategy.py` | Die Handelsregel — hier experimentierst du |
| `backtest.py` | Regel auf Vergangenheit testen, Kennzahlen ausgeben |
| `paper_trade.py` | Live-Daten, Spielgeld, kein echter Orderversand |

## Loslegen

`config.py` öffnen, dort `SYMBOL` und die Parameter ändern. Alles andere läuft von selbst.

## Warnung

Ich bin kein Finanzberater. Dieses Projekt ist Lernmaterial, keine Anlageempfehlung.
Unter 1–5 % realistisch: Ein Backtest sagt nichts über die Zukunft.
