#from config import tv, Interval
from tvDatafeed import TvDatafeed, Interval
import pandas as pd
from strategy import create_strategy_manager
import os
from dotenv import load_dotenv

load_dotenv()

TV_USERNAME= os.getenv("TV_USER")
TV_PASSWORD=os.getenv("TV_PASS")

if TV_USERNAME and TV_PASSWORD:
    tv=TvDatafeed(TV_USERNAME, TV_PASSWORD)
else:
    tv=TvDatafeed()

def fetch_data(symbol, exchange, bars) -> pd.DataFrame:
    df=tv.get_hist(
        symbol=symbol,
        exchange=exchange,
        interval=Interval.in_1_minute,
        n_bars=bars
    ) 
    df=df.reset_index()
    return df

if __name__=="__main__":
    print("--Fetching Trading View Data")
    df=fetch_data("AAPL", "NASDAQ", 200)
    print(df.head())

    print("\n--Running Strategies")
    manager=create_strategy_manager(df)

    all_signals=manager.get_all_signals()
    print("All strategy signals:", all_signals)

    consensus=manager.consensus_signal()
    print("consensus signal:", consensus)

    manager.set_active_strategy("MA_Crossover")
    print("Active strategy signal:", manager.get_signal())


'''

def fetch_data(symbol, exchange, bars):
    data = tv.get_hist(
        symbol=symbol,
        exchange=exchange,
        interval=Interval.in_1_minute,
        n_bars=bars
    )
    return data

if __name__ == "__main__":
    df = fetch_data("AAPL", "NASDAQ", 10)
    print(df.head())
    print("Shape of data:", df.shape) '''









'''from alpaca.data import StockHistoricalDataClient, StockTradesRequest
from datetime import datetime
#from data_fetcher import fetch_data #tradingview helper

# USE_ALPACA= True
# USE_TRADINGVIEW= False

print("\n--fetching data from Alpaca--")

data_client=StockHistoricalDataClient("PKU0ZOUIF89FOXHA8CRL","jhUmJhF3jKgoLx3WdPXyGC9Pvh1encOqkcdzshF7")

request_param=StockTradesRequest(
    symbol_or_symbols="AAPL",
    start=datetime(2025, 9, 3, 13,30 ),#datetime(year, month, date, hr in utc, mins in uts (9:30am ist))
    end=datetime(2025,9,3,13,45)
    )

trades=data_client.get_stock_trades(request_param)
print(trades)
print("Number of trades from Alpaca:", len(trades.data.get("AAPL", [])))
if trades.data.get("AAPL"):
    for t in trades.data["AAPL"]:
            print("Alpaca trade:", t)

#print("\n--fetching data from Trading View--")    
tv_data=fetch_data("AAPL", "NASDAQ", bars=20)
print(tv_data.tail())
#print("shape of data:", tv_data.shape) '''

'''from alpaca.data import StockHistoricalDataClient, StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from datetime import datetime, timedelta
from config import ALPACA_API_KEY, ALPACA_SECRET_KEY

# init client with paper keys
client = StockHistoricalDataClient(ALPACA_API_KEY, ALPACA_SECRET_KEY)

# last 15 minutes of bars
end = datetime.utcnow()
start = end - timedelta(minutes=15)

req = StockBarsRequest(
    symbol_or_symbols=["AAPL"],
    timeframe=TimeFrame.Minute,
    start=start,
    end=end,
    feed="iex"   

bars = client.get_stock_bars(req)
print("Bars fetched:", bars) 


#OTHER ALPACA OPTION
from alpaca.data import StockHistoricalDataClient, StockTradesRequest, StockBarsRequest
from datetime import datetime
from alpaca.data.timeframe import TimeFrame
from config import ALPACA_API_KEY, ALPACA_SECRET_KEY

print("\n--fetching bars from Alpaca--")

data_client = StockHistoricalDataClient(ALPACA_API_KEY, ALPACA_SECRET_KEY)

request_param=StockBarsRequest(
    symbol_or_symbols="AAPL",
    timeframe=TimeFrame.Minute,
    start=datetime(2025, 9, 3, 13,30 ),#datetime(year, month, date, hr in utc, mins in uts (9:30am ist))
    end=datetime(2025,9,3,13,45),
    feed="iex"
    )

try:
    bars = data_client.get_stock_bars(request_param)
    aapl_bars = bars.data.get("AAPL", [])
    print("Number of bars:", len(aapl_bars))
    for bar in aapl_bars:
      print(f"Time: {bar.timestamp}, Open: {bar.open}, High: {bar.high}, Low: {bar.low}, Close: {bar.close}, Volume: {bar.volume}") 
except Exception as e:
    print("Error fetching bars:", e)
'''