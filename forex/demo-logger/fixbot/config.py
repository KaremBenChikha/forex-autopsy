"""Hard limits. These are constants on purpose: nothing reads them from the environment or a file."""
import os

PRACTICE_HOST = "api-fxpractice.oanda.com"   # the only host the client will ever talk to
BASE_URL = f"https://{PRACTICE_HOST}"
ACCOUNT_CCY = "CAD"
PRACTICE_ID_PREFIX = "101-"                    # OANDA practice account ids start with 101-, live with 001-

INSTRUMENT = "USD_JPY"
PIP = 0.01
UNITS = 10_000            # 0.1 lot, the scheduled size
MAX_UNITS = 10_000        # hard cap per order
MAX_ENTRIES_PER_DAY = 1
MAX_ORDERS_PER_DAY = 2    # one entry, one exit (safety closes of the bot's own trades are always allowed)
MAX_SAFETY_CLOSES_PER_DAY = 3
STOP_PIPS = 20
MAX_CLOCK_OFFSET_MS = 250
TAG = "gotobi-bot"        # tradeClientExtensions.tag: how the bot recognises its own trades

BOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SECRETS = os.path.join(os.path.dirname(BOT_DIR), "secrets", "oanda-practice.env")
STOP_FILE = os.path.join(BOT_DIR, "STOP")
LOG_DIR = os.path.join(BOT_DIR, "log")

# Backtest reference (lab/searchA/FINDINGS.md, C2 holdout, net pips a trade by fill delay)
BACKTEST = {5: 1.47, 15: 1.15, 60: -0.52}
