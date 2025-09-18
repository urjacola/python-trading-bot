import pandas as pd
from data_handler import fetch_data
from strategy import StrategyManager, MovingAverageCrossover, BollingerBands, log_signal
from broker import Broker, log_trade
from database import init_db, get_db, Signal, Trade
import logging
#from logging import Logger

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s-%(levelname)s-%(message)s'
)
logger=logging.getLogger(__name__)

class SmartTradingEngine:
    def __init__(self, broker:Broker, max_position_size: float=5):
        self.broker=broker
        self.max_position_size=max_position_size
    
    def get_portfolio_info(self):
        #current portfolio info
        account=self.broker.get_account()
        positions=self.broker.get_position("AAPL")

        return{
            'cash': float(account.cash) if account else 0,
            'buying_power': float(account.buying_power) if account else 0,
            'portfolio_value': float(account.portfolio_value) if account else 0,
            'positions': positions

        }

    def calculate_position_size(self, current_price: float, available_cash:float):
        cash_allocation=available_cash*0.05 #5% of cash per trade, max 5 shares
        calculated_shares=int(cash_allocation/current_price)

        position_size=min(calculated_shares, self.max_position_size)
        position_size=max(1, position_size) #limits

        return position_size
    
    def should_trade(self, symbol:str, signal:str, current_price:float):
        portfolio=self.get_portfolio_info()
        current_position=self.broker.get_position("AAPL")

        logger.info(f"current {symbol} position: {current_position} shares")
        logger.info(f"available cash: {portfolio['cash']:,.2f}")

        if signal=="buy":
            if current_position>0:
                logger.info(f"already own {current_position} shares of {symbol}--skipping BUY")
                return False,0
            if portfolio['cash']<current_price:
                logger.warning(f"insufficient cash for {symbol} BUY")
                return False,0
            
            qty=self.calculate_position_size(current_price, portfolio['cash'])
            total_cost=qty*current_price

            if total_cost>portfolio['cash']:
                logger.warning(f"Not enough cash, need {total_cost:.2f}, currently have {portfolio['cash']:.2f}")
                return False,0
            
            logger.info(f"BUY APPROVED: {qty} for {total_cost:.2f}")
            return True,qty
        
        elif signal=="sell":
            if current_position<=0:
                logger.info(f"No {symbol} shares to sell")
                return False,0
            
            qty=abs(current_position)
            logger.info(f"SELL APPROVED: {qty} shares")
            return True, qty
        
        return False,0
    
    def execute_trade(self, symbol: str, signal:str, current_price:float):
        should_trade, quantity=self.should_trade(symbol, signal, current_price)

        if not should_trade:
            return None
        
        logger.info(f"executing {signal.upper()}:{quantity} shares of {symbol}")

        signal_record=log_signal(symbol, signal, current_price)
        logger.info(f"signal logged: ID{signal_record.id}")

        if signal=="buy":
            order=self.broker.place_market_order(symbol, quantity, "buy")
        else:
            order=self.broker.place_market_order(symbol, quantity, "sell")

        if order:
            logger.info(f"order executed: {order.id}")

            trade_record = log_trade(signal_record.id, current_price, size=quantity)
            logger.info(f" Trade logged: ID {trade_record.id}")
            
            try:
                with get_db() as db:
                    signal_to_update=db.query(Signal).filter(Signal.id==signal_record.id).first()
                    if signal_to_update:
                        signal_to_update.processed=True
                        db.commit()
                        logger.info(f"Signal {signal_record.id} marked as processed")
            except Exception as e:
                logger.warning(f"could not update signal processed status: {e}")
            
            return {
                'signal_id': signal_record.id,
                'trade_id': trade_record.id,
                'order_id': order.id,
                'quantity': quantity,
                'price': current_price
            }
        else:
            logger.error(f" Order failed")
            return None
    
    def print_portfolio_summary(self):
        
        portfolio = self.get_portfolio_info()         
        
        print("\n PORTFOLIO SUMMARY")
        print("="*50)
        print(f" Cash: ${portfolio['cash']:,.2f}")
        print(f" Buying Power: ${portfolio['buying_power']:,.2f}")
        print(f" Portfolio Value: ${portfolio['portfolio_value']:,.2f}")
        
        positions = portfolio['positions']
        if positions:
            print(f"\n POSITIONS ({len(positions)}):")
            for pos in positions:
                print(f"   {pos.symbol}: {pos.qty} shares @ ${float(pos.avg_entry_price):.2f}")
        else:
            print("\n POSITIONS: None")
        print("="*50)

def run_smart_trading_bot():
    """Main smart trading bot."""
    logger.info(" Starting Smart Trading Bot...")
    
    # Initialize
    init_db()
    broker = Broker()
    trading_engine = SmartTradingEngine(broker, max_position_size=5)     
    
    trading_engine.print_portfolio_summary()     
    
    logger.info(" Fetching market data...")
    df = fetch_data(symbol="AAPL", exchange="NASDAQ", bars=50)
    logger.info(f" Fetched {len(df)} data points")

    logger.info(" Generating trading signals...")
    manager = StrategyManager(df)
    manager.add_strategy("MA_Crossover", MovingAverageCrossover, short_window=5, long_window=20)
    manager.add_strategy("Bollinger_Bands", BollingerBands, window=20, num_std=2)
    
    all_signals = manager.get_all_signals()
    consensus = manager.consensus_signal()
    
    logger.info(f" Strategy signals: {all_signals}")
    logger.info(f" Consensus signal: {consensus}")
    
    
    current_price = float(df["close"].iloc[-1])
    logger.info(f" Current AAPL price: ${current_price:.2f}")
    
    # Execute trade
    if consensus in ["buy", "sell"]:
        result = trading_engine.execute_trade("AAPL", consensus, current_price)
        
        if result:
            logger.info(f" Trade successful!")
            logger.info(f" Signal ID: {result['signal_id']}")
            logger.info(f" Trade ID: {result['trade_id']}")
            logger.info(f" Order ID: {result['order_id']}")
        else:
            logger.info(" Trade not executed")
    else:
        logger.info(f" No action - signal is {consensus}")
    
    
    logger.info("\n Updated Portfolio:")
    trading_engine.print_portfolio_summary()
    
    # Show recent orders
    logger.info("\n Recent Orders:")
    broker.log_orders(limit=3)
    
    logger.info(" Bot cycle completed!")

if __name__ == "__main__":
    try:
        run_smart_trading_bot()
    except KeyboardInterrupt:
        logger.info(" Bot stopped by user")
    except Exception as e:
        logger.error(f" Error: {e}")
        import traceback
        traceback.print_exc()






