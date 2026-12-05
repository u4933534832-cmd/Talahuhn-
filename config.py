"""
Alle Einstellungen an einem Ort.

Hier aenderst du Symbol, Zeiteinheit und Strategie-Parameter.
Die anderen Dateien liest du am besten erst, wenn der Bot bei dir laeuft.
"""

# --- Markt ---------------------------------------------------------------

# Was gehandelt wird. Krypto laeuft rund um die Uhr, das macht Backtests einfach.
EXCHANGE = "binance"
SYMBOL = "BTC/USDT"

# Zeiteinheit der Kerzen. "1h" heisst: eine Kerze pro Stunde.
# Kleiner = mehr Signale = mehr Gebuehren. Schneller als "15m" solltest du nicht gehen.
TIMEFRAME = "1h"

# Wie weit zurueck getestet wird, in Kerzen.
# 10000 Stunden sind gut ein Jahr — genug, um Bullen- und Baerenphasen zu sehen.
LIMIT = 10000


# --- Strategie -----------------------------------------------------------

# Gleitende Durchschnitte: schneller und langsamer Schnitt.
# Die Regel ist bewusst simpel: kaufen, wenn der schnelle ueber den langsamen kreuzt.
# Genau hier sollst du experimentieren und die Zahlen veraendern.
FAST_MA = 20
SLOW_MA = 50


# --- Kosten (der Teil, den Anfaenger vergessen) --------------------------

# Gebuehr pro Order, in Prozent. 0.1 % ist ein realistischer Boersenwert;
# manche Boersen sind billiger, manche teurer. Ohne diese Zeile ist jeder
# Backtest zu optimistisch.
FEE_PCT = 0.1

# "Slippage": der Kurs rutscht beim Ausfuehren ein wenig weg. Auch ein Prozentwert.
SLIPPAGE_PCT = 0.05

# Startkapital fuer den Backtest, in USDT.
START_CAPITAL = 1000.0


# --- Ergebnis ------------------------------------------------------------

# Wohin Diagramm und Zusammenfassung geschrieben werden.
OUTPUT_DIR = "outputs"
