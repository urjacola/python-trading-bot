"""
Trading Engine - Intelligent position and risk management
"""
import logging
from typing import Dict, Optional, Tuple
from broker import Broker
from strategy import log_signal
from database import get_db, Signal, Trade
from datetime import datetime

logger = logging.getLogger(__name__)

class TradingEngine:
    def __init__(self, broker: Broker, max_position_size: float = 10, max_portfolio_risk: float = 0.02):
        self.broker = broker
        self.max_position_size = max_position_size  
        self.max_portfolio_risk = max_portfolio_risk 

    def get_portfolio_summary(self) -> Dict:
        """Get comprehensive portfolio information."""
        account = self.broker.get_account()
        positions = self.broker.list_positions()
        
        if not account:
            logger.error(" Cannot fetch account information")
            return {}
            
        portfolio_value = float(account.portfolio_value)
        cash = float(account.cash)
        buying_power = float(account.buying_power)
        
        
        position_summary = {}
        total_position_value = 0
        
        for pos in positions:
            symbol = pos.symbol
            qty = float(pos.qty)
            market_value = float(pos.market_value) if hasattr(pos, 'market_value') else 0
            avg_entry = float(pos.avg_entry_price) if hasattr(pos, 'avg_entry_price') else 0
            
            position_summary[symbol] = {
                'qty': qty,
                'market_value': market_value,
                'avg_entry_price': avg_entry,
                'side': 'long' if qty > 0 else 'short' if qty < 0 else 'flat'
            }
            total_position_value += abs(market_value)
        
        return {
            'portfolio_value': portfolio_value,
            'cash': cash,
            'buying_power': buying_power,
            'positions': position_summary,
            'total_position_value': total_position_value,
            'cash_percentage': (cash / portfolio_value) * 100 if portfolio_value > 0 else 0
        }
    
    def calculate_position_size(self, symbol: str, current_price: float, side: str) -> float:
        """Calculate appropriate position size based on risk management rules."""
        portfolio = self.get_portfolio_summary()
        
        if not portfolio:
            logger.error(" Cannot calculate position size - no portfolio data")
            return 0
        
        # Maximum dollar amount we can risk per trade
        max_dollar_risk = portfolio['portfolio_value'] * self.max_portfolio_risk
        
        # not factoring in volatility, stop loss distance, etc.
        position_dollar_value = min(
            max_dollar_risk * 10,  
            portfolio['buying_power'] * 0.25,  
            current_price * self.max_position_size  )
        
        
        position_size = position_dollar_value / current_price
        
        
        position_size = int(position_size)
        
        logger.info(f"💡 Calculated position size: {position_size} shares (${position_size * current_price:.2f})")
        
        return max(1, position_size) 
    
    def should_trade(self, symbol: str, signal: str, current_price: float) -> Tuple[bool, str, float]:
        """
        Determine if we should execute a trade based on current portfolio state.
        
        Returns: (should_trade, action, quantity)
        """
        portfolio = self.get_portfolio_summary()
        current_position = self.broker.get_position(symbol)
        
        logger.info(f"Current {symbol} position: {current_position} shares")
        logger.info(f" Cash available: ${portfolio.get('cash', 0):.2f}")
        logger.info(f" Portfolio value: ${portfolio.get('portfolio_value', 0):.2f}")
        
        # Decision logic
        if signal == "buy":
            if current_position > 0:
                logger.info(f" Already long {current_position} shares of {symbol} - skipping BUY")
                return False, "hold", 0
            
            
            if portfolio.get('buying_power', 0) < current_price:
                logger.warning(f"  Insufficient buying power for {symbol} BUY")
                return False, "hold", 0
            
            
            qty = self.calculate_position_size(symbol, current_price, "buy")
            total_cost = qty * current_price
            
            if total_cost > portfolio.get('buying_power', 0):
                logger.warning(f" Position size too large: ${total_cost:.2f} > ${portfolio.get('buying_power', 0):.2f}")
                return False, "hold", 0
            
            logger.info(f"BUY decision: {qty} shares at ${current_price:.2f}")
            return True, "buy", qty
            
        elif signal == "sell":
            if current_position <= 0:
                logger.info(f" No {symbol} position to sell (current: {current_position})")
                return False, "hold", 0
            
            
            qty = abs(current_position)
            
            logger.info(f"SELL decision: {qty} shares at ${current_price:.2f}")
            return True, "sell", qty
            
        else:  
            logger.info(" HOLD signal - no action required")
            return False, "hold", 0
    
    def execute_trade(self, symbol: str, signal: str, current_price: float) -> Optional[Dict]:
        
        should_trade, action, quantity = self.should_trade(symbol, signal, current_price)
        
        if not should_trade:
            return None
        
        
        signal_record = log_signal(symbol, signal, current_price)
        logger.info(f" Signal logged: ID {signal_record.id}")
        
        
        logger.info(f" Executing {action.upper()}: {quantity} shares of {symbol} at ${current_price:.2f}")
        
        if action == "buy":
            order_response = self.broker.place_market_order(symbol, quantity, "buy")
        elif action == "sell":
            order_response = self.broker.place_market_order(symbol, quantity, "sell")
        else:
            logger.error(f" Unknown action: {action}")
            return None
        
        if order_response:
            logger.info(f"Order placed successfully: {order_response.id}")
            
            
            from broker import log_trade
            trade_record = log_trade(signal_record.id, current_price, size=quantity)
            logger.info(f"📝 Trade logged: ID {trade_record.id}")
            
            return {
                'signal_id': signal_record.id,
                'trade_id': trade_record.id,
                'order_id': order_response.id,
                'action': action,
                'quantity': quantity,
                'price': current_price
            }
        else:
            logger.error(f" Order failed for {action} {quantity} shares of {symbol}")
            return None
    
    def print_portfolio_status(self):
        """Print a nice summary of current portfolio status."""
        portfolio = self.get_portfolio_summary()
        
        print("\n" + "="*60)
        print(" PORTFOLIO STATUS")
        print("="*60)
        print(f" Cash: ${portfolio.get('cash', 0):,.2f}")
        print(f" Buying Power: ${portfolio.get('buying_power', 0):,.2f}")
        print(f" Portfolio Value: ${portfolio.get('portfolio_value', 0):,.2f}")
        print(f" Cash %: {portfolio.get('cash_percentage', 0):.1f}%")
        
        positions = portfolio.get('positions', {})
        if positions:
            print(f"\n POSITIONS ({len(positions)}):")
            print("-" * 60)
            for symbol, pos in positions.items():
                side_emoji = "GREEN" if pos['side'] == 'long' else "RED" if pos['side'] == 'short' else "WHITE"
                print(f"{side_emoji} {symbol}: {pos['qty']} shares @ ${pos['avg_entry_price']:.2f} "
                      f"(Value: ${pos['market_value']:,.2f})")
        else:
            print("\n POSITIONS: None")
        
        print("="*60)
    
    def get_recent_performance(self, days: int = 7) -> Dict:
        """Get recent trading performance stats."""
        try:
            with get_db() as db:
                
                from datetime import datetime, timedelta
                cutoff_date = datetime.utcnow() - timedelta(days=days)
                
                recent_trades = db.query(Trade).filter(
                    Trade.open_time >= cutoff_date,
                    Trade.status == 'CLOSED',
                    Trade.pnl.isnot(None)
                ).all()
                
                if not recent_trades:
                    return {"trades": 0, "total_pnl": 0, "win_rate": 0}
                
                total_pnl = sum(trade.pnl for trade in recent_trades)
                winning_trades = len([t for t in recent_trades if t.pnl > 0])
                win_rate = (winning_trades / len(recent_trades)) * 100
                
                return {
                    "trades": len(recent_trades),
                    "total_pnl": total_pnl,
                    "win_rate": win_rate,
                    "avg_pnl": total_pnl / len(recent_trades)
                }
                
        except Exception as e:
            logger.error(f"Error calculating performance: {e}")
            return {"trades": 0, "total_pnl": 0, "win_rate": 0}