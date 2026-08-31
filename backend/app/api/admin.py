from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_admin
from app.models.user import User
from app.schemas.user import ApiResponse

router = APIRouter(prefix="/api/v1/admin", tags=["管理员"])


@router.get("/users", response_model=ApiResponse)
def list_users(
    page: int = 1,
    size: int = 20,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    total = db.query(User).count()
    users = db.query(User).order_by(User.id.desc()).offset((page - 1) * size).limit(size).all()
    items = [
        {
            "id": u.id,
            "username": u.username,
            "email": u.email,
            "is_admin": bool(u.is_admin),
            "is_member": bool(u.is_member),
            "interview_count": u.interview_count,
            "register_time": u.register_time.isoformat() if u.register_time else None,
            "last_login_time": u.last_login_time.isoformat() if u.last_login_time else None,
        }
        for u in users
    ]
    return ApiResponse(code=0, message="success", data={"total": total, "page": page, "size": size, "items": items})


@router.put("/users/{user_id}/member", response_model=ApiResponse)
def toggle_member(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return ApiResponse(code=404, message="用户不存在", data=None)
    user.is_member = 1 if not user.is_member else 0
    db.commit()
    return ApiResponse(code=0, message="success", data={"user_id": user_id, "is_member": bool(user.is_member)})


@router.put("/users/{user_id}/admin", response_model=ApiResponse)
def toggle_admin(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(get_current_admin),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return ApiResponse(code=404, message="用户不存在", data=None)
    user.is_admin = 1 if not user.is_admin else 0
    db.commit()
    return ApiResponse(code=0, message="success", data={"user_id": user_id, "is_admin": bool(user.is_admin)})
