from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from datetime import datetime, date
from decimal import Decimal, ROUND_HALF_UP
from fastapi.responses import FileResponse
import random
import sqlite3

from db import get_conn, init_db

# --------------------
# App Init
# --------------------
app = FastAPI(title="Stocky")

init_db()

# Serve static frontend
app.mount("/static", StaticFiles(directory="static"), name="static")


# --------------------
# Models
# --------------------
class RewardReq(BaseModel):
    user_id: str
    stock_symbol: str
    quantity: Decimal
    rewarded_at: datetime
    idempotency_key: str


# --------------------
# Mock Price Service
# --------------------
def get_price(symbol: str) -> Decimal:
    return Decimal(random.uniform(500, 3500)).quantize(
        Decimal("0.0001"), ROUND_HALF_UP
    )


# --------------------
# Root → Frontend
# --------------------
@app.get("/")
def root():
    return RedirectResponse("/static/index.html")



@app.get("/favicon.ico")
def favicon():
    return FileResponse("static/favicon.ico")



# --------------------
# POST /reward
# --------------------
@app.post("/reward")
def reward(req: RewardReq):
    conn = get_conn()
    cur = conn.cursor()

    try:
        cur.execute("BEGIN")

        cur.execute("""
            INSERT INTO reward_events (
                user_id, stock_symbol, quantity, rewarded_at, idempotency_key
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            req.user_id,
            req.stock_symbol,
            str(req.quantity),  # Decimal → str (important)
            req.rewarded_at.isoformat(),
            req.idempotency_key
        ))

        event_id = cur.lastrowid

        price = get_price(req.stock_symbol)
        stock_value = (price * req.quantity).quantize(Decimal("0.0001"))
        fees = (stock_value * Decimal("0.008")).quantize(Decimal("0.0001"))

        ledger_rows = [
            (event_id, "STOCK_INVENTORY", str(stock_value), "0", "STOCK"),
            (event_id, "CASH", "0", str(stock_value), "INR"),
            (event_id, "FEES", "0", str(fees), "INR")
        ]

        cur.executemany("""
            INSERT INTO ledger (event_id, account, debit, credit, currency)
            VALUES (?, ?, ?, ?, ?)
        """, ledger_rows)

        conn.commit()
        return {"status": "SUCCESS", "event_id": event_id}

    except sqlite3.IntegrityError:
        conn.rollback()
        return {"status": "DUPLICATE_REQUEST"}

    except Exception as e:
        conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        conn.close()


# --------------------
# GET /today-stocks/{userId}
# --------------------
@app.get("/today-stocks/{user_id}")
def today_stocks(user_id: str):
    today = date.today().isoformat()
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        SELECT stock_symbol, quantity, rewarded_at
        FROM reward_events
        WHERE user_id = ?
          AND date(rewarded_at) = ?
    """, (user_id, today))

    rows = cur.fetchall()
    conn.close()

    return [dict(row) for row in rows]


# --------------------
# Portfolio Helper
# --------------------
def compute_portfolio(user_id: str):
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        SELECT stock_symbol, SUM(quantity) as qty
        FROM reward_events
        WHERE user_id = ?
        GROUP BY stock_symbol
    """, (user_id,))

    rows = cur.fetchall()
    conn.close()

    result = []
    for row in rows:
        price = get_price(row["stock_symbol"])
        qty = Decimal(row["qty"])
        value = (qty * price).quantize(Decimal("0.01"))

        result.append({
            "stock_symbol": row["stock_symbol"],
            "quantity": float(qty),
            "price": float(price),
            "inr_value": float(value)
        })

    return result


# --------------------
# GET /portfolio/{userId}
# --------------------
@app.get("/portfolio/{user_id}")
def portfolio(user_id: str):
    return compute_portfolio(user_id)


# --------------------
# GET /stats/{userId}
# --------------------
@app.get("/stats/{user_id}")
def stats(user_id: str):
    today = date.today().isoformat()
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        SELECT stock_symbol, SUM(quantity) as qty
        FROM reward_events
        WHERE user_id = ?
          AND date(rewarded_at) = ?
        GROUP BY stock_symbol
    """, (user_id, today))

    today_rewards = {
        row["stock_symbol"]: float(row["qty"])
        for row in cur.fetchall()
    }

    conn.close()

    portfolio_data = compute_portfolio(user_id)
    total_value = round(sum(item["inr_value"] for item in portfolio_data), 2)

    return {
        "today_rewards": today_rewards,
        "portfolio_value_inr": total_value
    }


# --------------------
# GET /historical-inr/{userId}
# --------------------
@app.get("/historical-inr/{user_id}")
def historical_inr(user_id: str):
    today = date.today().isoformat()
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            date(rewarded_at) as day,
            stock_symbol,
            SUM(quantity) as qty
        FROM reward_events
        WHERE user_id = ?
          AND date(rewarded_at) < ?
        GROUP BY day, stock_symbol
        ORDER BY day
    """, (user_id, today))

    rows = cur.fetchall()
    conn.close()

    daily_values = {}

    for row in rows:
        day = row["day"]
        price = get_price(row["stock_symbol"])
        value = (Decimal(row["qty"]) * price).quantize(Decimal("0.01"))

        daily_values.setdefault(day, Decimal("0.00"))
        daily_values[day] += value

    return {day: float(amount) for day, amount in daily_values.items()}
