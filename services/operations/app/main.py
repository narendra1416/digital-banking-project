import os
import logging
from fastapi import FastAPI, HTTPException
import httpx

logger = logging.getLogger(__name__)
app=FastAPI(title="Read-only Operations Status")

@app.get("/health/live")
def live(): return {"status":"alive"}
@app.get("/health/ready")
def ready(): return {"status":"ready"}
@app.get("/operations/status")
def status():
    names=os.getenv("SERVICE_URLS","").split(",")
    statuses=[]
    for item in names:
        if "=" not in item: continue
        name,url=item.split("=",1)
        try:
            with httpx.Client(timeout=1.5) as client:
                response=client.get(f"{url}/health/live")
                response.raise_for_status()
            state="healthy"
        except httpx.HTTPError as exc:
            logger.warning("Health check failed for %s: %s", name, exc)
            state="unavailable"
        statuses.append({"service":name,"status":state})
    return {"synthetic":True,"read_only":True,"services":statuses}
@app.get("/operations/summary")
def summary():
    return {"synthetic":True,"read_only":True,
            "summary":"This endpoint reports synthetic service health; it is not an AI assistant and cannot change account state.",
            "context":["synthetic account balances","synthetic service health","no PII","no secrets"]}
