
import os
from pathlib import Path
from dotenv import load_dotenv
from tvDatafeed import TvDatafeed, Interval

TV_USER = os.getenv("TV_USER")
TV_PASS = os.getenv("TV_PASS")

# init TradingView client
tv = TvDatafeed(username=TV_USER, password=TV_PASS)

load_dotenv()  
BASE_DIR = Path(__file__).resolve().parent
dotenv_path = BASE_DIR / ".env"
load_dotenv(dotenv_path=dotenv_path)

BASE_DIR = Path(__file__).resolve().parent

ALPACA_API_KEY = os.getenv("APCA_API_KEY_ID")
ALPACA_SECRET_KEY = os.getenv("APCA_API_SECRET_KEY")
ALPACA_BASE_URL = os.getenv("APCA_API_BASE_URL")

ORDER_SIZE=1

# -------------------------
# Database
# -------------------------
# Default: file-based sqlite in project folder
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'trading.db'}")

# -------------------------
# Strategy & app defaults
# -------------------------
SYMBOL = os.getenv("SYMBOL", "AAPL")
TIMEFRAME = os.getenv("TIMEFRAME", "1D")      # e.g. '1Min','5Min','15Min','1D'
SHORT_WINDOW = int(os.getenv("SHORT_WINDOW", 10))
LONG_WINDOW = int(os.getenv("LONG_WINDOW", 30))
ORDER_SIZE = float(os.getenv("ORDER_SIZE", 1.0))  # default quantity per order

# -------------------------
# Logging / misc
# -------------------------
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
