from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.email import send_verify_code_email, verify_code
from app.schemas.user import RegisterSchema, LoginSchema, ChangePasswordSchema, SendVerifyCodeSchema, ApiResponse
from app.services.user import UserService
from app.models.user import User

router = APIRouter(prefix="/api/v1/user", tags=["用户"])


@router.get("/check", response_model=ApiResponse)
def check_exists(username: str = None, email: str = None, db: Session = Depends(get_db)):
    if username:
        user = db.query(User).filter(User.username == username).first()
        if user:
            return ApiResponse(code=409, message="用户名已存在", data={"field": "username", "exists": True})
    if email:
        user = db.query(User).filter(User.email == email).first()
        if user:
            return ApiResponse(code=409, message="邮箱已存在", data={"field": "email", "exists": True})
    return ApiResponse(code=0, message="可用", data={"exists": False})


@router.post("/send-verify-code", response_model=ApiResponse)
def send_verify_code(data: SendVerifyCodeSchema):
    """发送邮箱验证码"""
    send_verify_code_email(data.email)
    return ApiResponse(code=0, message="验证码已发送，5分钟内有效")


@router.post("/register", response_model=ApiResponse)
def register(data: RegisterSchema, db: Session = Depends(get_db)):
    """注册（需验证码）"""
    if not verify_code(data.email, data.verify_code):
        raise HTTPException(status_code=400, detail="验证码错误或已过期")
    user = UserService.register(db, data)
    return ApiResponse(
        code=0,
        message="注册成功",
        data={
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "register_time": user.register_time.isoformat() if user.register_time else None,
        }
    )


@router.post("/login", response_model=ApiResponse)
def login(data: LoginSchema, db: Session = Depends(get_db)):
    result = UserService.login(db, data.email, data.password)
    return ApiResponse(
        code=0,
        message="登录成功",
        data=result,
    )


@router.put("/password", response_model=ApiResponse)
def change_password(
    data: ChangePasswordSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """修改密码（需验证码）"""
    if not verify_code(current_user.email, data.verify_code):
        raise HTTPException(status_code=400, detail="验证码错误或已过期")
    UserService.change_password(db, current_user.id, data.old_password, data.new_password)
    return ApiResponse(code=0, message="密码修改成功")


@router.get("/info", response_model=ApiResponse)
def get_user_info(current_user: User = Depends(get_current_user)):
    return ApiResponse(
        code=0,
        message="success",
        data={
            "id": current_user.id,
            "username": current_user.username,
            "email": current_user.email,
            "avatar": current_user.avatar,
            "interview_count": current_user.interview_count,
            "avg_score": float(current_user.avg_score) if current_user.avg_score else None,
            "highest_score": float(current_user.highest_score) if current_user.highest_score else None,
            "is_admin": bool(current_user.is_admin),
            "is_member": bool(current_user.is_member),
            "last_login_time": current_user.last_login_time.isoformat() if current_user.last_login_time else None,
            "register_time": current_user.register_time.isoformat() if current_user.register_time else None,
        }
    )
