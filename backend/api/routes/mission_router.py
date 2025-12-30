from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.models.base import get_db
from backend.models.domain import Mission
from backend.api.schemas import MissionResponse
from pydantic import BaseModel
import uuid
import json

mission_router = APIRouter()

@mission_router.get("/{mission_id}", response_model=MissionResponse)
def get_mission_status(mission_id: str, db: Session = Depends(get_db)):
    mission = db.query(Mission).filter(Mission.id == mission_id).first()
    if not mission:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mission not found")
    return mission
