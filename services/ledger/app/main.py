import os
import uuid
import json
import logging
import threading
import time
from decimal import Decimal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, text, Column, String, Numeric, ForeignKey, Integer
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, Session
import pika
from app.accounting import build_transfer_entries

logger = logging.getLogger(__name__)
DATABASE_URL = os.getenv("DATABASE_URL") or URL.create(
    "postgresql+psycopg",
    username=os.getenv("POSTGRES_USER", "banking"),
    password=os.getenv("POSTGRES_PASSWORD", "banking"),
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=5432,
    database=os.getenv("POSTGRES_DB", "banking"),
)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
Base = declarative_base()

class Journal(Base):
    __tablename__ = "journals"
    __table_args__ = {"schema": "ledger"}
    id = Column(String, primary_key=True)
    transfer_id = Column(String, unique=True, nullable=False)
    description = Column(String, nullable=False)

class Entry(Base):
    __tablename__ = "entries"
    __table_args__ = {"schema": "ledger"}
    id = Column(String, primary_key=True)
    journal_id = Column(String, ForeignKey("ledger.journals.id"), nullable=False)
    account_id = Column(String, nullable=False)
    debit = Column(Numeric(18, 2), nullable=False)
    credit = Column(Numeric(18, 2), nullable=False)

class LedgerBalance(Base):
    __tablename__ = "balances"
    __table_args__ = {"schema": "ledger"}
    account_id = Column(String, primary_key=True)
    balance = Column(Numeric(18, 2), nullable=False)

class LedgerOutbox(Base):
    __tablename__ = "outbox"
    __table_args__ = {"schema": "ledger"}
    id = Column(String, primary_key=True)
    event_id = Column(String, unique=True, nullable=False)
    payload = Column(String, nullable=False)
    status = Column(String, nullable=False, default="pending")
    attempts = Column(Integer, nullable=False, default=0)

app = FastAPI(title="Ledger Service", version="1.0.0")

@app.on_event("startup")
def startup():
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS ledger"))
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        for account_id, balance in [("demo-checking", "12540.75"), ("demo-savings", "8400.00"), ("demo-fx", "320.50")]:
            if not session.get(LedgerBalance, account_id):
                session.add(LedgerBalance(account_id=account_id, balance=Decimal(balance)))
        session.commit()
    threading.Thread(target=publish_pending_events, daemon=True).start()

@app.get("/health/live")
def live(): return {"status":"alive"}

@app.get("/health/ready")
def ready():
    with engine.connect() as conn: conn.execute(text("SELECT 1"))
    return {"status":"ready"}

@app.get("/accounts/{account_id}")
def get_balance(account_id: str):
    with Session(engine) as session:
        row = session.get(LedgerBalance, account_id)
        if not row: raise HTTPException(404, "Synthetic account not found")
        return {"account_id": account_id, "balance": str(row.balance), "currency":"USD"}

class PostingRequest(BaseModel):
    transfer_id: str = Field(min_length=1, max_length=128)
    source_account_id: str
    destination_account_id: str
    amount: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    correlation_id: str = Field(min_length=1, max_length=128)

def publish_pending_events():
    url = os.getenv("RABBITMQ_URL")
    while True:
        if not url:
            time.sleep(5)
            continue
        connection = None
        try:
            with Session(engine) as session:
                event = (
                    session.query(LedgerOutbox)
                    .filter(LedgerOutbox.status == "pending")
                    .order_by(LedgerOutbox.id)
                    .with_for_update(skip_locked=True)
                    .first()
                )
                if event is None:
                    session.rollback()
                    time.sleep(2)
                    continue
                connection = pika.BlockingConnection(pika.URLParameters(url))
                channel = connection.channel()
                channel.exchange_declare(exchange="banking.events", exchange_type="topic", durable=True)
                channel.confirm_delivery()
                confirmed = channel.basic_publish(
                    exchange="banking.events",
                    routing_key="ledger.posted.v1",
                    body=event.payload,
                    properties=pika.BasicProperties(delivery_mode=2),
                    mandatory=True,
                )
                if not confirmed:
                    raise RuntimeError("RabbitMQ did not confirm the ledger event")
                event.status = "sent"
                event.attempts += 1
                session.commit()
        except Exception:
            logger.exception("Could not publish a pending ledger event; it will be retried")
            time.sleep(5)
        finally:
            if connection is not None and connection.is_open:
                connection.close()

@app.post("/internal/postings")
def post(req: PostingRequest):
    amount = Decimal(str(req.amount))
    try:
        postings = build_transfer_entries(req.source_account_id, req.destination_account_id, amount)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    with Session(engine) as session:
        locked_balances = (
            session.query(LedgerBalance)
            .filter(LedgerBalance.account_id.in_([req.source_account_id, req.destination_account_id]))
            .order_by(LedgerBalance.account_id)
            .with_for_update()
            .all()
        )
        balances = {row.account_id: row for row in locked_balances}
        source = balances.get(req.source_account_id)
        dest = balances.get(req.destination_account_id)
        if not source or not dest: raise HTTPException(404, "Synthetic account not found")
        existing = session.query(Journal).filter(Journal.transfer_id == req.transfer_id).first()
        if existing:
            return {"status":"posted","transfer_id":req.transfer_id,"idempotent":True}
        if source.balance < amount: raise HTTPException(409, "Insufficient synthetic funds")
        journal_id = str(uuid.uuid4())
        event_id = str(uuid.uuid4())
        event_payload = {
            "event_id": event_id,
            "event_type": "ledger.posted.v1",
            "transfer_id": req.transfer_id,
            "amount": str(amount),
            "source_account_id": "demo-account",
            "destination_account_id": "demo-account",
            "correlation_id": req.correlation_id,
        }
        try:
            session.add(Journal(id=journal_id, transfer_id=req.transfer_id, description=f"Synthetic transfer {req.transfer_id}"))
            session.flush()
            session.add_all([
                Entry(id=str(uuid.uuid4()), journal_id=journal_id, account_id=account_id, debit=debit, credit=credit)
                for account_id, debit, credit in postings
            ])
            source.balance -= amount
            dest.balance += amount
            session.add(LedgerOutbox(
                id=str(uuid.uuid4()),
                event_id=event_id,
                payload=json.dumps(event_payload),
                status="pending",
                attempts=0,
            ))
            session.commit()
        except Exception:
            session.rollback()
            raise
    return {"status":"posted","transfer_id":req.transfer_id,"idempotent":False}
