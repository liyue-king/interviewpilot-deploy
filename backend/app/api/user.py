import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.email import send_verify_code_email, verify_code
from app.core.ratelimit import check_action_interval, check_rate_limit
from app.schemas.user import RegisterSchema, LoginSchema, ChangePasswordSchema, ChangePasswordSimpleSchema, UpdateProfileSchema, SendVerifyCodeSchema, ForgotPasswordResetSchema, ApiResponse
from app.services.user import UserService
from app.models.user import User
from app.core.security import create_access_token, hash_password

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
    """发送邮箱验证码（60s 限频防刷）"""
    check_action_interval(f"send-code:{data.email}", 60, "验证码发送过于频繁，请 60 秒后再试")
    send_verify_code_email(data.email)
    return ApiResponse(code=0, message="验证码已发送，5分钟内有效")


@router.post("/register", response_model=ApiResponse)
def register(data: RegisterSchema, db: Session = Depends(get_db)):
    """注册（需验证码）。先查重再核销验证码，避免验证码被白白烧掉。"""
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=409, detail="用户名已被注册，请更换")
    if db.query(User).filter(User.email == data.email).first():
        raise HTTPException(status_code=409, detail="该邮箱已被注册，可直接登录")
    if not verify_code(data.email, data.verify_code):
        raise HTTPException(status_code=400, detail="验证码错误或已过期")
    user = UserService.register(db, data)
    access_token = create_access_token(user.id)
    return ApiResponse(
        code=0,
        message="注册成功",
        data={
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": user.id,
            "username": user.username,
            "email": user.email,
            "is_admin": bool(user.is_admin),
            "is_member": bool(user.is_member),
            "register_time": user.register_time.isoformat() if user.register_time else None,
        }
    )


@router.post("/login", response_model=ApiResponse)
def login(data: LoginSchema, request: Request, db: Session = Depends(get_db)):
    """登录（Redis 限流：IP 20次/分 + 账号 5次/分，防暴力刷接口）"""
    ip = request.client.host if request.client else "unknown"
    check_rate_limit(f"login:ip:{ip}", 20, 60, "登录请求过于频繁，请稍后再试")
    check_rate_limit(f"login:email:{data.email}", 5, 60, "该账号登录尝试过多，请 1 分钟后再试")
    result = UserService.login(db, data.email, data.password)
    return ApiResponse(
        code=0,
        message="登录成功",
        data=result,
    )


@router.post("/forgot-password/send-code", response_model=ApiResponse)
def forgot_password_send_code(data: SendVerifyCodeSchema, db: Session = Depends(get_db)):
    """忘记密码-发送验证码：校验邮箱已注册，60s 限频，验证码入 Redis(5min TTL)"""
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="该邮箱未注册")
    check_action_interval(f"forgot-code:{data.email}", 60, "验证码发送过于频繁，请 60 秒后再试")
    send_verify_code_email(data.email)
    return ApiResponse(code=0, message="验证码已发送，5分钟内有效")


@router.post("/forgot-password/reset", response_model=ApiResponse)
def forgot_password_reset(data: ForgotPasswordResetSchema, db: Session = Depends(get_db)):
    """忘记密码-重置：核销验证码（一次性）后写入新密码"""
    user = db.query(User).filter(User.email == data.email).first()
    if not user:
        raise HTTPException(status_code=404, detail="该邮箱未注册")
    if not verify_code(data.email, data.verify_code):
        raise HTTPException(status_code=400, detail="验证码错误或已过期")
    user.password_hash = hash_password(data.new_password)
    db.commit()
    return ApiResponse(code=0, message="密码重置成功，请使用新密码登录")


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


@router.put("/profile", response_model=ApiResponse)
def update_profile(
    data: UpdateProfileSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """更新用户资料（用户名）"""
    user = UserService.update_profile(db, current_user.id, data.username)
    return ApiResponse(
        code=0,
        message="资料更新成功",
        data={
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "avatar": user.avatar,
        },
    )


@router.post("/avatar", response_model=ApiResponse)
async def upload_avatar(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """上传用户头像"""
    # 校验文件类型
    allowed_types = {"image/jpeg", "image/png", "image/gif", "image/webp"}
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail="仅支持 JPG/PNG/GIF/WebP 格式")
    # 校验文件大小（5MB）
    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="图片大小不能超过 5MB")
    # 保存文件
    ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "png"
    filename = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads", "avatars")
    os.makedirs(upload_dir, exist_ok=True)
    filepath = os.path.join(upload_dir, filename)
    with open(filepath, "wb") as f:
        f.write(contents)
    avatar_url = f"/uploads/avatars/{filename}"
    user = UserService.update_avatar(db, current_user.id, avatar_url)
    return ApiResponse(
        code=0,
        message="头像上传成功",
        data={"avatar": avatar_url},
    )


@router.put("/password-simple", response_model=ApiResponse)
def change_password_simple(
    data: ChangePasswordSimpleSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """修改密码（无需验证码，需旧密码验证）"""
    UserService.change_password_simple(db, current_user.id, data.old_password, data.new_password)
    return ApiResponse(code=0, message="密码修改成功")
