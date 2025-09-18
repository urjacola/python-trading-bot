#print(">>> broker.py is running")

import logging
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, GetOrdersRequest
from alpaca.trading.enums import OrderSide, TimeInForce, OrderType
from alpaca.common.exceptions import APIError
import time
from database import init_db, get_db, Signal, Trade
from datetime import datetime




from config import ALPACA_API_KEY, ALPACA_SECRET_KEY, ALPACA_BASE_URL, ORDER_SIZE

logger=logging.getLogger(__name__)
logger.setLevel(logging.INFO)

class Broker:
    def __init__(self, paper: bool = True):
        self.client=TradingClient(
            api_key= ALPACA_API_KEY,
            secret_key=ALPACA_SECRET_KEY,
            paper=paper
        )

    def get_account(self):
        try:
            account=self.client.get_account()
            return account
        except APIError as e:
            logging.error(f"Account fetch failed: {e}")
            return None
        
    def place_market_order(self, symbol: str, qty: float= ORDER_SIZE, side: str="buy"):
        try:
            m_order=MarketOrderRequest(
                symbol=symbol,
                qty=qty,
                side=OrderSide.BUY if side.lower()=="buy" else OrderSide.SELL,
                time_in_force= TimeInForce.DAY
            )
            response=self.client.submit_order(m_order)      
            logger.info(f"Market order placed: {response}")  
            return response
        except APIError as e:
            logger.error(f"Market order failed: {e}")
            return None
        
    def place_limit_order(self, symbol: str, side: str, limit_price: float, qty:float=ORDER_SIZE):
        try:
            l_order=LimitOrderRequest(
                symbol=symbol,                 
                side=OrderSide.BUY if side.lower()=="buy" else OrderSide.SELL,
                time_in_force=TimeInForce.DAY,
                limit_price=limit_price,
                qty=qty
            )
            response=self.client.submit_order(l_order)
            logger.info(f"Limit order placed: {response}")
            return response
        except APIError as e:
            logger.error(f"Limit order failed: {e}")
            return None
        
    def cancel_order(self, order_id: str):
        try:
            self.client.cancel_order_by_id(order_id)
            logger.info(f"order {order_id} cancelled")
            return True
        except APIError as e:
            logger.error(f"cancel failed: {e}")
            return False
        
    def list_positions(self):
        try:
            return self.client.get_all_positions()
        except APIError as e:
            logger.error(f"list position failed: {e}")
            return []
        
    def get_position(self, symbol: str):
        try:
            pos = self.client.get_open_position(symbol)
            return float(pos.qty)  # ✅ convert to number
        except APIError:
            return 0.0 
        
    def log_account_details(self):
    #Fetch and log account details in a clean format
        try:
            account = self.client.get_account()
            logger.info("=== Account Details ===")
            logger.info(f"ID: {account.id}")
            logger.info(f"Status: {account.status}")
            logger.info(f"Cash: ${account.cash}")
            logger.info(f"Buying Power: ${account.buying_power}")
            logger.info(f"Portfolio Value: ${account.portfolio_value}")
            logger.info(f"Equity: ${account.equity}")
            logger.info(f"Initial Margin: ${account.initial_margin}")
            logger.info(f"Maintenance Margin: ${account.maintenance_margin}")
            logger.info(f"Daytrade Count: {account.daytrade_count}")
            logger.info("=======================")
            return account 
        except APIError as e:
            logger.error(f"Account details fetch failed: {e}")
            return None 
        
    def log_orders(self, status: str = "all", limit: int = 10):
    #Fetch and log recent orders in a clean format"""
        try:
            # Map status string to Alpaca enums (or leave as string if "all")
            params = GetOrdersRequest(status=status) if status != "all" else GetOrdersRequest()
            orders = self.client.get_orders(filter=params)

            if not orders:
                logger.info("No orders found.")
                return []

            logger.info("=== Recent Orders ===")
            for o in orders[:limit]:  # apply limit manually
                logger.info(
                    f"[{o.submitted_at}] {o.side.upper()} {o.qty} {o.symbol} "
                    f"@ {o.order_type.value} | Status: {o.status.value}"
                )
            logger.info("=====================")
            return orders
        except APIError as e:
            logger.error(f"Order fetch failed: {e}")
            return [] 
        
def log_trade(signal_id, open_price, size):
    with get_db() as db:
        trade= Trade(
            signal_id=signal_id,
            open_price=open_price,
            size=size,
            status="OPEN"

        )
        db.add(trade)
        db.commit()
        db.refresh(trade)
        return trade


        
if __name__=="__main__":
    b=Broker()
    b.log_account_details()
    b.log_orders(limit=5)
    positions=b.list_positions()
    if positions:
        print("\n=== Current Positions ===")
        for pos in positions:
            print(f"{pos.symbol}: {pos.qty} shares @ {pos.avg_entry_price}")
    else:
        print("\nNo open positions.")
   
   




