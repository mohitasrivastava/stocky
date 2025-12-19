import sqlite3

DB_NAME = "stocky.db"

def get_conn():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS reward_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id TEXT,
        stock_symbol TEXT,
        quantity NUMERIC,
        rewarded_at TEXT,
        idempotency_key TEXT UNIQUE
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS ledger (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id INTEGER,
        account TEXT,
        debit NUMERIC,
        credit NUMERIC,
        currency TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS stock_prices (
        stock_symbol TEXT,
        price NUMERIC,
        price_time TEXT,
        PRIMARY KEY (stock_symbol, price_time)
    )
    """)

    conn.commit()
    conn.close()
