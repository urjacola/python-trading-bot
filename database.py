# database.py
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    Boolean,
    JSON,
)
from sqlalchemy.orm import sessionmaker, declarative_base, relationship
from datetime import datetime
from contextlib import contextmanager
from config import DATABASE_URL

Base = declarative_base()

# Engine & session factory
engine = create_engine(DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Signal(Base):
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False)
    symbol = Column(String, index=True, nullable=False)
    side = Column(String, nullable=False)  # BUY / SELL
    price = Column(Float, nullable=False)
    processed = Column(Boolean, default=False)
    raw = Column(JSON, nullable=True)

    trades = relationship("Trade", back_populates="signal")
    def __repr__(self):
        return f"<Signal(id={self.id}, symbol={self.symbol}, side={self.side}, price={self.price})"
    


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    signal_id = Column(Integer, ForeignKey("signals.id"), nullable=True)
    open_time = Column(DateTime, default=datetime.utcnow, nullable=False)
    open_price = Column(Float, nullable=False)
    size = Column(Float, nullable=False, default=0)
    status = Column(String, default="OPEN")  # OPEN / CLOSED
    close_time = Column(DateTime, nullable=True)
    close_price = Column(Float, nullable=True)
    pnl = Column(Float, nullable=True)

    signal = relationship("Signal", back_populates="trades")
    def __repr__(self):
        return f"Trade(id={self.id}, signal_id={self.signal_id}, status={self.status}, pnl={self.pnl})"
    


def init_db():
    """Create tables if they don't exist."""
    print(f"initialising database at {DATABASE_URL}")
    Base.metadata.create_all(bind=engine)
    print("SUCCESSFULLY created database tables")


@contextmanager
def get_db():
    
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        db.rollback()
        print("database error:{e}")
        raise
    finally:
        db.close()

def test_database_connection():
    #testing database connection
    try:
        with get_db() as db:
            from sqlalchemy import text
            result=db.execute(text("SELECT 1")).fetchone()
            print("SUCCESFULL database connection")
            return True
    except Exception as e:
        print(f"FAILED database connection: {e}")
        return False
    
def count_records():
    try:
        with get_db() as db:
            signal_count=db.query(Signal).count()
            trade_count=db.query(Trade).count()
            print(f"Signals in database: {signal_count}")
            print(f"Trades in database: {trade_count}")
    except Exception as e:
        print(f"ERROR in counting records: {e}")
        return 0,0
    
if __name__=="__main__":
    print("setting up database..")
    init_db()
    test_database_connection()
    count_records()
