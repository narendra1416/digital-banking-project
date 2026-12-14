import os, threading, time, logging
from fastapi import FastAPI
import pika

logger = logging.getLogger(__name__)
app=FastAPI(title="Synthetic Notification Service")
notifications=[]

@app.on_event("startup")
def startup(): threading.Thread(target=consume,daemon=True).start()
@app.get("/health/live")
def live(): return {"status":"alive"}
@app.get("/health/ready")
def ready(): return {"status":"ready"}
@app.get("/notifications")
def get_notifications(): return {"items":notifications[-20:],"synthetic":True}

def consume():
    url=os.getenv("RABBITMQ_URL")
    while url:
        try:
            connection=pika.BlockingConnection(pika.URLParameters(url))
            channel=connection.channel()
            channel.exchange_declare(exchange="banking.events",exchange_type="topic",durable=True)
            channel.queue_declare(queue="notification.ledger-posted",durable=True)
            channel.queue_bind(queue="notification.ledger-posted",exchange="banking.events",routing_key="ledger.posted.v1")
            def callback(ch,method,properties,body):
                notifications.append({"message":"Synthetic transfer completed","event":body.decode()[:500]})
                ch.basic_ack(delivery_tag=method.delivery_tag)
            channel.basic_consume(queue="notification.ledger-posted",on_message_callback=callback)
            channel.start_consuming()
        except Exception:
            logger.exception("Notification consumer failed; reconnecting")
            time.sleep(5)
