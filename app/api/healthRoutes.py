from fastapi import APIRouter, Depends, HTTPException
from database.databaseManager import getConnection, engine
from sqlalchemy.orm import Session
from sqlalchemy import select

router = APIRouter(prefix="/health", tags=["health"])

@router.get("/live")
def appLiveStatus():
    return {"status":"alive"}

@router.get("/ready")
def appReadyStatus():
    try:
        with Session(engine) as session:
            session.execute(select(1))
        return {"status":"ready"}
    except Exception:
        raise HTTPException(status_code=503, detail="Database not reachable")
    