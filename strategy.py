import pandas as pd
import numpy as np
from database import get_db, Signal
from datetime import datetime

class BaseStrategy:
    """Abstract base strategy class."""
    def __init__(self, data: pd.DataFrame):
        self.data = data.copy()  # Make a copy to avoid modifying original data
    
    def generate_signal(self):
        raise NotImplementedError("Must implement in subclass")

class MovingAverageCrossover(BaseStrategy):
    """Moving Average Crossover strategy."""
    def __init__(self, data, short_window=5, long_window=20):
        super().__init__(data)
        self.short_window = short_window
        self.long_window = long_window
    
    def generate_signal(self):
        # Compute short-term and long-term moving averages
        self.data['short_ma'] = self.data['close'].rolling(window=self.short_window).mean()
        self.data['long_ma'] = self.data['close'].rolling(window=self.long_window).mean()
        
        # Generate buy/sell signals based on crossover
        self.data['signal'] = 0
        self.data.loc[self.data['short_ma'] > self.data['long_ma'], 'signal'] = 1
        self.data.loc[self.data['short_ma'] < self.data['long_ma'], 'signal'] = -1
        
        # Return the latest signal as string
        latest_signal = self.data['signal'].iloc[-1]
        if latest_signal == 1:
            return "buy"
        elif latest_signal == -1:
            return "sell"
        else:
            return "hold"

class BollingerBands(BaseStrategy):
    """Bollinger Bands strategy."""
    def __init__(self, data, window=20, num_std=2):
        super().__init__(data)
        self.window = window
        self.num_std = num_std
    
    def generate_signal(self):
        # Compute rolling mean and standard deviation
        self.data['rolling_mean'] = self.data['close'].rolling(window=self.window).mean()
        self.data['rolling_std'] = self.data['close'].rolling(window=self.window).std()
        
        # Compute upper and lower bands
        self.data['upper_band'] = self.data['rolling_mean'] + (self.data['rolling_std'] * self.num_std)
        self.data['lower_band'] = self.data['rolling_mean'] - (self.data['rolling_std'] * self.num_std)
        
        # Generate buy/sell signals
        self.data['signal'] = 0
        self.data.loc[self.data['close'] < self.data['lower_band'], 'signal'] = 1  # Buy when below lower band
        self.data.loc[self.data['close'] > self.data['upper_band'], 'signal'] = -1  # Sell when above upper band
        
        # Return the latest signal as string
        latest_signal = self.data['signal'].iloc[-1]
        if latest_signal == 1:
            return "buy"
        elif latest_signal == -1:
            return "sell"
        else:
            return "hold"

class StrategyManager:
    """Manages multiple trading strategies and decides which one to use."""
    def __init__(self, data: pd.DataFrame):
        self.data = data
        self.strategies = {}
        self.active_strategy = None
    
    def add_strategy(self, name: str, strategy_class, **kwargs):
        """Add a strategy to the manager."""
        self.strategies[name] = strategy_class(self.data, **kwargs)
    
    def set_active_strategy(self, name: str):
        """Set which strategy to use for trading decisions."""
        if name in self.strategies:
            self.active_strategy = name
            print(f"Active strategy set to: {name}")
        else:
            raise ValueError(f"Strategy '{name}' not found. Available strategies: {list(self.strategies.keys())}")
    
    def get_signal(self, strategy_name=None):
        """Get trading signal from specified strategy or active strategy."""
        if strategy_name:
            if strategy_name in self.strategies:
                return self.strategies[strategy_name].generate_signal()
            else:
                raise ValueError(f"Strategy '{strategy_name}' not found")
        elif self.active_strategy:
            return self.strategies[self.active_strategy].generate_signal()
        else:
            raise ValueError("No active strategy set")
    
    def get_all_signals(self):
        """Get signals from all strategies."""
        signals = {}
        for name, strategy in self.strategies.items():
            signals[name] = strategy.generate_signal()
        return signals
    
    def consensus_signal(self):
        """Get consensus signal from all strategies (majority vote)."""
        signals = self.get_all_signals()
        buy_count = sum(1 for signal in signals.values() if signal == "buy")
        sell_count = sum(1 for signal in signals.values() if signal == "sell")
        
        if buy_count > sell_count:
            return "buy"
        elif sell_count > buy_count:
            return "sell"
        else:
            return "hold"
        
def create_strategy_manager(data: pd.DataFrame) -> StrategyManager:
    """Factory to create a StrategyManager with default strategies."""
    manager = StrategyManager(data)
    manager.add_strategy("MA_Crossover", MovingAverageCrossover, short_window=5, long_window=20)
    manager.add_strategy("Bollinger_Bands", BollingerBands, window=20, num_std=2)
    return manager

def log_signal(symbol, side, price, raw=None):
    with get_db() as db:
        signal= Signal(
            symbol=symbol,
            side=side,
            price=price,
            timestamp=datetime.utcnow(),
            raw=raw
        )
        db.add(signal)
        db.commit()
        db.refresh(signal)
        return signal
        

