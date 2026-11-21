"""Check the server and the RDS connection."""
from fastapi import APIRouter

from ..db import query

router = APIRouter(tags=["health"])


@router.get("/health")
def health():
    """Server is up"""
    return {"status": "ok"}


@router.get("/health/db")
def health_db():
    """Server can reach RDS"""
    row = query("SELECT current_database() AS database, version() AS version")[0]
    return {"status": "ok", **row}
