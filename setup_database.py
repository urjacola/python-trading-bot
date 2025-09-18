#!/usr/bin/env python3
"""
Database setup and management script for trading bot.
Run this to initialize the database and view your trading data.
"""

import os
import sqlite3
import pandas as pd
from pathlib import Path
from database import init_db, get_db, Signal, Trade
from datetime import datetime
from sqlalchemy import text

def setup_database():
    """Initialize the database and create tables."""
    print("Setting up trading database...")
    
    # Get the database path
    base_dir = Path(__file__).resolve().parent
    db_path = base_dir / 'trading.db'
    
    print(f"Database will be created at: {db_path}")
    
    # Initialize the database (creates tables)
    init_db()
    
    if db_path.exists():
        print("Database created successfully!")
        print(f"Database size: {db_path.stat().st_size} bytes")
    else:
        print(" Database creation failed!")
        return False
    
    return True

def view_signals(limit=20):
    """View recent trading signals."""
    print(f"\n=== Recent Signals (Last {limit}) ===")
    
    try:
        with get_db() as db:
            signals = db.query(Signal).order_by(Signal.timestamp.desc()).limit(limit).all()
            
            if not signals:
                print("No signals found in database.")
                return
            
            # Convert to DataFrame for nice display
            signal_data = []
            for signal in signals:
                signal_data.append({
                    'ID': signal.id,
                    'Timestamp': signal.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
                    'Symbol': signal.symbol,
                    'Side': signal.side,
                    'Price': f"${signal.price:.2f}",
                    'Processed': signal.processed
                })
            
            df = pd.DataFrame(signal_data)
            print(df.to_string(index=False))
            
    except Exception as e:
        print(f"Error fetching signals: {e}")

def view_trades(limit=20):
    """View recent trades."""
    print(f"\n=== Recent Trades (Last {limit}) ===")
    
    try:
        with get_db() as db:
            trades = db.query(Trade).order_by(Trade.open_time.desc()).limit(limit).all()
            
            if not trades:
                print("No trades found in database.")
                return
            
            # Convert to DataFrame for nice display
            trade_data = []
            for trade in trades:
                trade_data.append({
                    'ID': trade.id,
                    'Signal_ID': trade.signal_id,
                    'Open_Time': trade.open_time.strftime('%Y-%m-%d %H:%M:%S'),
                    'Open_Price': f"${trade.open_price:.2f}",
                    'Size': trade.size,
                    'Status': trade.status,
                    'Close_Time': trade.close_time.strftime('%Y-%m-%d %H:%M:%S') if trade.close_time else 'N/A',
                    'Close_Price': f"${trade.close_price:.2f}" if trade.close_price else 'N/A',
                    'PnL': f"${trade.pnl:.2f}" if trade.pnl else 'N/A'
                })
            
            df = pd.DataFrame(trade_data)
            print(df.to_string(index=False))
            
    except Exception as e:
        print(f"Error fetching trades: {e}")

def view_trade_summary():
    """View trading summary statistics."""
    print("\n=== Trading Summary ===")
    
    try:
        with get_db() as db:
            # Count signals by side
            buy_signals = db.query(Signal).filter(Signal.side == 'buy').count()
            sell_signals = db.query(Signal).filter(Signal.side == 'sell').count()
            
            # Count trades by status
            open_trades = db.query(Trade).filter(Trade.status == 'OPEN').count()
            closed_trades = db.query(Trade).filter(Trade.status == 'CLOSED').count()
            
            # Get total PnL (only for closed trades)
            from sqlalchemy import text
            result = db.execute(text("SELECT SUM(pnl) FROM trades WHERE pnl IS NOT NULL")).fetchone()
            total_pnl = result[0] if result[0] is not None else 0
            
            print(f"Total Buy Signals: {buy_signals}")
            print(f"Total Sell Signals: {sell_signals}")
            print(f"Open Trades: {open_trades}")
            print(f"Closed Trades: {closed_trades}")
            print(f"Total P&L: ${total_pnl:.2f}")
            
    except Exception as e:
        print(f"Error getting summary: {e}")

def export_to_csv():
    """Export trading data to CSV files for analysis."""
    print("\n=== Exporting Data to CSV ===")
    
    try:
        base_dir = Path(__file__).resolve().parent
        
        # Export signals
        with get_db() as db:
            signals = db.query(Signal).all()
            if signals:
                signal_data = []
                for signal in signals:
                    signal_data.append({
                        'id': signal.id,
                        'timestamp': signal.timestamp,
                        'symbol': signal.symbol,
                        'side': signal.side,
                        'price': signal.price,
                        'processed': signal.processed
                    })
                
                signals_df = pd.DataFrame(signal_data)
                signals_csv = base_dir / 'signals_export.csv'
                signals_df.to_csv(signals_csv, index=False)
                print(f"Signals exported to: {signals_csv}")
            
            # Export trades
            trades = db.query(Trade).all()
            if trades:
                trade_data = []
                for trade in trades:
                    trade_data.append({
                        'id': trade.id,
                        'signal_id': trade.signal_id,
                        'open_time': trade.open_time,
                        'open_price': trade.open_price,
                        'size': trade.size,
                        'status': trade.status,
                        'close_time': trade.close_time,
                        'close_price': trade.close_price,
                        'pnl': trade.pnl
                    })
                
                trades_df = pd.DataFrame(trade_data)
                trades_csv = base_dir / 'trades_export.csv'
                trades_df.to_csv(trades_csv, index=False)
                print(f"Trades exported to: {trades_csv}")
    
    except Exception as e:
        print(f"Error exporting data: {e}")

def clear_database():
    """Clear all data from the database (use with caution!)."""
    response = input("\n  This will delete ALL trading data. Are you sure? (type 'YES' to confirm): ")
    
    if response == 'YES':
        try:
            with get_db() as db:
                db.query(Trade).delete()
                db.query(Signal).delete()
                db.commit()
            print("Database cleared successfully!")
        except Exception as e:
            print(f"Error clearing database: {e}")
    else:
        print("Database clear cancelled.")

def main():
    """Main menu for database management."""
    while True:
        print("\n" + "="*50)
        print("🔧 Trading Bot Database Manager")
        print("="*50)
        print("1. Setup/Initialize Database")
        print("2. View Recent Signals")
        print("3. View Recent Trades")
        print("4. View Trading Summary")
        print("5. Export Data to CSV")
        print("6. Clear Database ( Danger Zone)")
        print("0. Exit")
        print("-"*50)
        
        choice = input("Select an option: ").strip()
        
        if choice == '1':
            setup_database()
        elif choice == '2':
            view_signals()
        elif choice == '3':
            view_trades()
        elif choice == '4':
            view_trade_summary()
        elif choice == '5':
            export_to_csv()
        elif choice == '6':
            clear_database()
        elif choice == '0':
            print("Goodbye! 👋")
            break
        else:
            print("Invalid option. Please try again.")

if __name__ == "__main__":
    main()