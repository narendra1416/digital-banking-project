import os, json, threading, time, logging
from fastapi import FastAPI
from sqlalchemy import create_engine, text, Column, String
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, Session
import pika

logger = logging.getLogger(__name__)
DATABASE_URL = os.getenv("DATABASE_URL") or URL.create(
    "postgresql+psycopg",
    username=os.getenv("POSTGRES_USER", "banking"),
    password=os.getenv("POSTGRES_PASSWORD", "banking"),
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=5432,
    database=os.getenv("POSTGRES_DB", "banking"),
)
engine=create_engine(DATABASE_URL,pool_pre_ping=True)
Base=declarative_base()
class Transaction(Base):
    __tablename__="transactions"; __table_args__={"schema":"history"}
    event_id=Column(String,primary_key=True)
    transfer_id=Column(String,nullable=False)
    amount=Column(String,nullable=False)
    status=Column(String,nullable=False)

app=FastAPI(title="Transaction History")

@app.on_event("startup")
def startup():
    with engine.begin() as conn: conn.execute(text("CREATE SCHEMA IF NOT EXISTS history"))
    Base.metadata.create_all(engine)
    threading.Thread(target=consume,daemon=True).start()

@app.get("/health/live")
def live(): return {"status":"alive"}
@app.get("/health/ready")
def ready():
    with engine.connect() as conn: conn.execute(text("SELECT 1"))
    return {"status":"ready"}
@app.get("/transactions")
def transactions():
    with Session(engine) as s:
        rows=s.query(Transaction).all()
        return {"items":[{"event_id":r.event_id,"transfer_id":r.transfer_id,"amount":r.amount,"status":"completed","synthetic":True} for r in rows]}

def consume():
    url=os.getenv("RABBITMQ_URL")
    while url:
        try:
            connection=pika.BlockingConnection(pika.URLParameters(url))
            channel=connection.channel()
            channel.exchange_declare(exchange="banking.events",exchange_type="topic",durable=True)
            channel.queue_declare(queue="history.ledger-posted",durable=True)
            channel.queue_bind(queue="history.ledger-posted",exchange="banking.events",routing_key="ledger.posted.v1")
            def callback(ch,method,properties,body):
                payload=json.loads(body)
                with Session(engine) as s:
                    if not s.get(Transaction,payload["event_id"]):
                        s.add(Transaction(event_id=payload["event_id"],transfer_id=payload["transfer_id"],amount=payload["amount"],status="completed"))
                        s.commit()
                ch.basic_ack(delivery_tag=method.delivery_tag)
            channel.basic_qos(prefetch_count=10)
            channel.basic_consume(queue="history.ledger-posted",on_message_callback=callback)
            channel.start_consuming()
        except Exception:
            logger.exception("History consumer failed; reconnecting")
            time.sleep(5)
