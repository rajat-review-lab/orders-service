"""Application entry point: builds the FastAPI app and wires the routers together."""

import sqlite3
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status

from app import auth
from app.db import get_db, init_db
from app.models import LoginIn, TokenOut
from app.routes import admin, customers, orders, products


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Make sure the schema exists before serving traffic."""
    init_db()
    yield


app = FastAPI(title="orders-service", version="0.3.0", lifespan=lifespan)
app.include_router(customers.router)
app.include_router(products.router)
app.include_router(orders.router)
app.include_router(admin.router)


@app.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, conn: sqlite3.Connection = Depends(get_db)) -> dict:
    """Exchange an email and password for a new API token."""
    token = auth.issue_token(conn, body.email, body.password)
    if token is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid credentials")
    return {"token": token}


@app.get("/health")
def health() -> dict:
    """Liveness probe used by the deployment."""
    return {"status": "ok"}
