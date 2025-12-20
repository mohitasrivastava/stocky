uvicorn app:app --reload  => start command
doubleclick on index.html
python -m venv venv                                    
./venv/Scripts/activate
pip install -r requirements.txt

 “This system treats stock rewards as financial events, uses a ledger for correctness, derives portfolios from history, and handles real-world market edge cases.”
 
http://127.0.0.1:8000/static/index.html
http://127.0.0.1:8000/reward => Post

{
  "user_id": "user_101",
  "stock_symbol": "RELIANCE",
  "quantity": 1.25,
  "rewarded_at": "2025-12-18T10:30:00Z",
  "idempotency_key": "6c2c2c6e-3d78-4f52-9e7c-bbd12c54c111"
}


http://127.0.0.1:8000/today-stocks/{userId}

http://127.0.0.1:8000/stats/{userId}
http://127.0.0.1:8000/portfolio/{userId}
http://127.0.0.1:8000/historical-inr/{userId}

debit == credit

Key principles:

Event-based reward recording

Double-entry ledger for financial correctness

Immutable reward events

Client sends idempotency_key

DB enforces uniqueness

Prevents replay attacks

Safe retries

Edge Cases Handled
Duplicate rewards	Idempotency key
Rounding errors	Decimal quantization
Price downtime	Last known / mock
Adjustments	Negative ledger entries
Stock splits	Multiplier strategy
Correct Design = Idempotency + Transaction


////////////////////not handled well currently///////////////////////////
Stock splits / mergers / delisting

Example: 1 share becomes 2 shares

Past rewards must stay unchanged

Corporate action table:

corporate_actions (
  stock_symbol,
  action_type,
  ratio,
  effective_date
)
//////if wants to apply  but not handled//////////////
Reward Events (immutable)
        ↓
Corporate Actions (multipliers)
        ↓
Read-Time Adjustment
        ↓
Accurate Portfolio

////Actual flow/////////////////////////////
Request
 ↓
Validate RewardReq
 ↓
BEGIN TRANSACTION
 ↓
Insert reward_event (idempotent)
 ↓
Compute price & fees
 ↓
Insert 3 ledger rows
 ↓
COMMIT

