"""
GLOF Lakes Router
"""

from fastapi import APIRouter
from typing import List
from ..models.schemas import GlofLakeItem
from ..services.glof_service import glof_service

router = APIRouter(prefix="/api/glof", tags=["GLOF Module"])

@router.get("/lakes", response_model=List[GlofLakeItem])
def get_glacial_lakes():
    return glof_service.get_all_lakes()
