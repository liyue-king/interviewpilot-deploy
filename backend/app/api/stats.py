from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.schemas.user import ApiResponse
from app.services.stats import StatsService
from app.models.user import User

router = APIRouter(prefix="/api/v1/stats", tags=["统计"])


@router.get("/trend", response_model=ApiResponse)
def get_trend(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = StatsService.get_trend(db, current_user.id)
    return ApiResponse(code=0, message="success", data=result)


@router.get("/ability-radar", response_model=ApiResponse)
def get_ability_radar(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = StatsService.get_ability_radar(db, current_user.id)
    return ApiResponse(code=0, message="success", data=result)


@router.get("/weakness-cloud", response_model=ApiResponse)
def get_weakness_cloud(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = StatsService.get_weakness_cloud(db, current_user.id)
    return ApiResponse(code=0, message="success", data=result)
