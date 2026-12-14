from fastapi import FastAPI

app = FastAPI(title="Customer Service")

CUSTOMERS = [{"customer_id":"demo-customer-001","display_name":"Avery Demo","status":"active","synthetic":True}]

@app.get("/health/live")
def live(): return {"status":"alive"}
@app.get("/health/ready")
def ready(): return {"status":"ready"}
@app.get("/customers")
def customers(): return {"items":CUSTOMERS}
