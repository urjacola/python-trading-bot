from broker import Broker
from database import get_db, Signal, Trade
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_order_status():    
    print("DETAILED ORDER & POSITION CHECK")    
    
    broker = Broker(paper=True)
    
    
    print("\nRECENT ORDERS (Detailed):")
    print("-" * 40)
    try:
        orders = broker.client.get_orders()
        if orders:
            for i, order in enumerate(orders[:5]):  # Show last 5 orders
                print(f"\nOrder #{i+1}:")
                print(f"   ID: {order.id}")
                print(f"   Symbol: {order.symbol}")
                print(f"   Side: {order.side}")
                print(f"   Quantity: {order.qty}")
                print(f"   Status: {order.status}")
                print(f"   Submitted: {order.submitted_at}")
                print(f"   Filled Qty: {order.filled_qty}")
                print(f"   Filled Price: {order.filled_avg_price}")
                
                if order.status.value == 'filled':
                    print(f"   FILLED at ${order.filled_avg_price}")
                elif order.status.value == 'new':
                    print(f"   PENDING (waiting to fill)")
                elif order.status.value == 'canceled':
                    print(f"   CANCELED")
                else:
                    print(f"   Status: {order.status.value}")
        else:
            print("   No orders found")
            
    except Exception as e:
        print(f"   Error getting orders: {e}")
    

    print("\nALL POSITIONS:")
    print("-" * 40)
    try:
        positions = broker.list_positions()
        if positions:
            total_value = 0
            for pos in positions:
                market_val = float(pos.market_value) if hasattr(pos, 'market_value') else 0
                unrealized_pl = float(pos.unrealized_pl) if hasattr(pos, 'unrealized_pl') else 0
                
                print(f"   {pos.symbol}: {pos.qty} shares")
                print(f"      Entry: ${float(pos.avg_entry_price):.2f}")
                print(f"      Current Value: ${market_val:.2f}")
                print(f"      P&L: ${unrealized_pl:.2f}")
                total_value += market_val
                print()
            
            print(f"   Total Position Value: ${total_value:.2f}")
        else:
            print("   No positions found")
    except Exception as e:
        print(f"   Error getting positions: {e}")
    
    
    print("\nAAPL SPECIFIC CHECK:")
    print("-" * 40)
    try:
        aapl_qty = broker.get_position("AAPL")
        print(f"   AAPL Shares: {aapl_qty}")
        
        if aapl_qty > 0:
            print(f"   You own {aapl_qty} AAPL shares!")
        else:
            print(f"   No AAPL position yet")
            
    except Exception as e:
        print(f"   Error checking AAPL: {e}")
    
    
    print("\nACCOUNT STATUS:")
    print("-" * 40)
    try:
        account = broker.get_account()
        print(f"   Cash: ${float(account.cash):,.2f}")
        print(f"   Buying Power: ${float(account.buying_power):,.2f}")
        print(f"   Portfolio Value: ${float(account.portfolio_value):,.2f}")
        
        #check buying power
        initial_buying_power = 198689.60  
        current_buying_power = float(account.buying_power)
        difference = initial_buying_power - current_buying_power
        
        print(f"   Buying Power Change: ${difference:.2f}")
        if difference > 1000:  
            print(f"   Looks like orders executed! (${difference:.2f} used)")
        elif difference > 0:
            print(f"   Small change detected (${difference:.2f})")
        else:
            print(f"   No significant buying power change")
            
    except Exception as e:
        print(f"   Error getting account: {e}")
    
    
    print("\nDATABASE vs REALITY:")
    print("-" * 40)
    try:
        with get_db() as db:
            recent_signals = db.query(Signal).order_by(Signal.timestamp.desc()).limit(3).all()
            recent_trades = db.query(Trade).order_by(Trade.open_time.desc()).limit(3).all()
            
            print(f"   Recent Signals in DB: {len(recent_signals)}")
            for signal in recent_signals:
                print(f"      {signal.timestamp}: {signal.side} {signal.symbol} @ ${signal.price}")
            
            print(f"   Recent Trades in DB: {len(recent_trades)}")
            for trade in recent_trades:
                print(f"      Trade ID {trade.id}: ${trade.open_price} x{trade.size} ({trade.status})")
                
    except Exception as e:
        print(f"   Database error: {e}")
    
    print("\n" + "="*60)

def check_market_hours():
    """Check if markets are currently open."""
    from datetime import datetime
    import pytz
    
    
    et_tz = pytz.timezone('US/Eastern')
    now_et = datetime.now(et_tz)
    
    # Market hours: 9:30 AM - 4:00 PM ET, Monday-Friday
    market_open = now_et.replace(hour=9, minute=30, second=0, microsecond=0)
    market_close = now_et.replace(hour=16, minute=0, second=0, microsecond=0)
    
    is_weekday = now_et.weekday() < 5  # Monday=0, Friday=4
    is_market_hours = market_open <= now_et <= market_close
    
    print(f"\nMARKET STATUS:")
    print(f"   Current ET Time: {now_et.strftime('%Y-%m-%d %H:%M:%S %Z')}")
    print(f"   Is Weekday: {'Yes' if is_weekday else 'No (Weekend)'}")
    print(f"   Market Hours: 9:30 AM - 4:00 PM ET")
    
    if is_weekday and is_market_hours:
        print(f"   MARKETS ARE OPEN - Orders should execute quickly")
    elif is_weekday:
        print(f"   MARKETS ARE CLOSED - Orders will execute at next open")
    else:
        print(f"   WEEKEND - Orders will execute Monday at 9:30 AM ET")

if __name__ == "__main__":
    check_order_status()
    check_market_hours()