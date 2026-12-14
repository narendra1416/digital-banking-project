import os
from fastapi import FastAPI, HTTPException
import httpx

LEDGER_URL = os.getenv("LEDGER_URL", "http://localhost:8003")
app = FastAPI(title="Account Service")

@app.get("/health/live")
def live(): return {"status":"alive"}

@app.get("/health/ready")
def ready():
    try:
        with httpx.Client(timeout=2) as client:
            response = client.get(f"{LEDGER_URL}/health/ready")
            response.raise_for_status()
    except httpx.HTTPError as exc:
        raise HTTPException(503, "Ledger service is unavailable") from exc
    return {"status": "ready"}

@app.get("/accounts")
def accounts():
    result=[]
    for account_id, name in [("demo-checking","Everyday Checking"),("demo-savings","Demo Savings"),("demo-fx","Travel Balance")]:
        try:
            with httpx.Client(timeout=2) as client:
                response = client.get(f"{LEDGER_URL}/accounts/{account_id}")
                response.raise_for_status()
        except httpx.HTTPError as exc:
            raise HTTPException(503, "Ledger service is unavailable") from exc
        try:
            balance = response.json()["balance"]
        except (ValueError, KeyError, TypeError) as exc:
            raise HTTPException(502, "Ledger returned an invalid account response") from exc
        result.append({"account_id":account_id,"name":name,"balance":balance,"currency":"USD","synthetic":True})
    return {"items":result}
