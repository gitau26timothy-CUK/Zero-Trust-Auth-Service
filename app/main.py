from fastapi import FastAPI
from app.routes import auth, jwks, well_known, mfa, webauthn, device, device_admin
from app.db import init_db
import json
import os

app = FastAPI(title="Zero-Trust Auth Service (skeleton)")

app.include_router(auth.router)
app.include_router(jwks.router)
app.include_router(well_known.router)
app.include_router(mfa.router)
app.include_router(webauthn.router)
app.include_router(device.router)
app.include_router(device_admin.router)


@app.on_event("startup")
def on_startup():
    init_db()
    # Export OpenAPI spec to file for documentation/consumers
    try:
        spec = app.openapi()
        path = os.path.join(os.getcwd(), "openapi.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(spec, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


@app.get("/health")
def health():
    return {"status": "ok"}
