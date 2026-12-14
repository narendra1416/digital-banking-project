import os
import uuid
import threading
import time
import logging
from decimal import Decimal
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text, Column, String, Numeric, Integer
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, Session
from sqlalchemy.exc import IntegrityError
import httpx

logger = logging.getLogger(__name__)
DATABASE_URL = os.getenv("DATABASE_URL") or URL.create(
    "postgresql+psycopg",
    username=os.getenv("POSTGRES_USER", "banking"),
    password=os.getenv("POSTGRES_PASSWORD", "banking"),
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=5432,
    database=os.getenv("POSTGRES_DB", "banking"),
)
LEDGER_URL = os.getenv("LEDGER_URL", "http://localhost:8003")
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
Base = declarative_base()

class TransferRequest(BaseModel):
    source_account_id: str = Field(min_length=1, max_length=128)
    destination_account_id: str = Field(min_length=1, max_length=128)
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    description: str = "Synthetic demo transfer"

class TransferRow(Base):
    __tablename__ = "transfers"
    __table_args__ = {"schema": "transfer"}
    id = Column(String, primary_key=True)
    idem_key = Column(String, unique=True, nullable=False)
    source_account_id = Column(String, nullable=False)
    destination_account_id = Column(String, nullable=False)
    amount = Column(Numeric(18, 2), nullable=False)
    description = Column(String, nullable=False)
    status = Column(String, nullable=False)

class Outbox(Base):
    __tablename__ = "outbox"
    __table_args__ = {"schema": "transfer"}
    id = Column(String, primary_key=True)
    transfer_id = Column(String, nullable=False)
    status = Column(String, nullable=False)
    attempts = Column(Integer, nullable=False, default=0)

app = FastAPI(title="Transfer Service", version="1.0.0")

@app.on_event("startup")
def startup():
    with engine.begin() as conn: conn.execute(text("CREATE SCHEMA IF NOT EXISTS transfer"))
    Base.metadata.create_all(engine)
    threading.Thread(target=outbox_worker, daemon=True).start()

@app.get("/health/live")
def live(): return {"status":"alive"}

@app.get("/health/ready")
def ready():
    with engine.connect() as conn: conn.execute(text("SELECT 1"))
    return {"status":"ready"}

def post_to_ledger(row, correlation_id):
    timeout = httpx.Timeout(3.0)
    try:
        with httpx.Client(timeout=timeout) as client:
            response = client.post(f"{LEDGER_URL}/internal/postings", json={
                "transfer_id": row.id,
                "source_account_id": row.source_account_id,
                "destination_account_id": row.destination_account_id,
                "amount": str(row.amount),
                "correlation_id": correlation_id,
            })
    except httpx.HTTPError as exc:
        logger.warning("Ledger is unavailable for transfer %s: %s", row.id, exc)
        return "pending", "Ledger is unavailable; transfer will be retried"
    if response.status_code == 200:
        return "posted", None
    if response.status_code in (409, 404):
        detail = response.json().get("detail", "Ledger rejected transfer")
        return "failed", str(detail)
    return "pending", f"Ledger unavailable ({response.status_code})"

@app.post("/transfers", status_code=201)
def create_transfer(req: TransferRequest,
                    idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=1, max_length=128),
                    x_correlation_id: str | None = Header(default=None, alias="X-Correlation-ID")):
    if req.source_account_id == req.destination_account_id:
        raise HTTPException(400, "Source and destination must differ")
    with Session(engine) as session:
        existing = session.query(TransferRow).filter(TransferRow.idem_key == idempotency_key).first()
        if existing:
            same_request = (
                existing.source_account_id == req.source_account_id
                and existing.destination_account_id == req.destination_account_id
                and existing.amount == req.amount
            )
            if not same_request:
                raise HTTPException(409, "Idempotency key was already used for a different transfer")
            return {"transfer_id":existing.id,"status":existing.status,"idempotent":True}
        transfer_id = str(uuid.uuid4())
        row = TransferRow(id=transfer_id, idem_key=idempotency_key,
                          source_account_id=req.source_account_id, destination_account_id=req.destination_account_id,
                          amount=req.amount, description=req.description[:200], status="pending")
        outbox = Outbox(id=str(uuid.uuid4()), transfer_id=transfer_id, status="pending", attempts=0)
        session.add_all([row, outbox])
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
            existing = session.query(TransferRow).filter(TransferRow.idem_key == idempotency_key).first()
            if existing is None:
                raise
            same_request = (
                existing.source_account_id == req.source_account_id
                and existing.destination_account_id == req.destination_account_id
                and existing.amount == req.amount
            )
            if not same_request:
                raise HTTPException(409, "Idempotency key was already used for a different transfer")
            return {"transfer_id":existing.id,"status":existing.status,"idempotent":True}

    status, error = post_to_ledger(row, x_correlation_id or str(uuid.uuid4()))
    with Session(engine) as session:
        saved = session.get(TransferRow, transfer_id)
        if saved is None:
            raise RuntimeError("Transfer record disappeared before ledger response was saved")
        saved.status = status
        outbox = session.query(Outbox).filter(Outbox.transfer_id == transfer_id).first()
        if outbox is not None:
            outbox.attempts += 1
            if status == "posted":
                outbox.status = "sent"
            elif status == "failed":
                outbox.status = "failed"
        session.commit()
    if status == "failed":
        raise HTTPException(409, error)
    return {"transfer_id":transfer_id,"status":status,"idempotent":False}

@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: str):
    with Session(engine) as session:
        row = session.get(TransferRow, transfer_id)
        if not row: raise HTTPException(404, "Transfer not found")
        return {"transfer_id":row.id,"status":row.status,"amount":str(row.amount),
                "source_account_id":"demo-account","destination_account_id":"demo-account"}

def outbox_worker():
    while True:
        try:
            with Session(engine) as session:
                outbox = session.query(Outbox).filter(Outbox.status == "pending").first()
                if outbox:
                    row = session.get(TransferRow, outbox.transfer_id)
                    if row:
                        status, _ = post_to_ledger(row, "outbox-worker")
                        if status == "posted":
                            row.status = "posted"
                            outbox.status = "sent"
                        elif status == "failed":
                            row.status = "failed"
                            outbox.status = "failed"
                        outbox.attempts += 1
                        session.commit()
        except Exception:
            logger.exception("Transfer outbox retry failed")
        time.sleep(5)
