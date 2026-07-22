import re
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator


class SendVerifyCodeSchema(BaseModel):
    email: EmailStr


class RegisterSchema(BaseModel):
    username: str
    email: EmailStr
    password: str
    confirm_password: str
    verify_code: str

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]{3,15}$", v):
            raise ValueError("用户名4-16位，字母/数字/下划线，不能以数字开头")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8 or len(v) > 20:
            raise ValueError("密码长度8-20位")
        if not re.search(r"[A-Z]", v):
            raise ValueError("密码必须包含大写字母")
        if not re.search(r"[a-z]", v):
            raise ValueError("密码必须包含小写字母")
        if not re.search(r"\d", v):
            raise ValueError("密码必须包含数字")
        return v

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "password" in info.data and v != info.data["password"]:
            raise ValueError("两次输入的密码不一致")
        return v


class RegisterResponse(BaseModel):
    id: int
    username: str
    email: str
    register_time: datetime

    class Config:
        from_attributes = True


class LoginSchema(BaseModel):
    email: EmailStr
    password: str


class ForgotPasswordResetSchema(BaseModel):
    email: EmailStr
    verify_code: str
    new_password: str
    confirm_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 8 or len(v) > 20:
            raise ValueError("密码长度8-20位")
        if not re.search(r"[A-Z]", v):
            raise ValueError("密码必须包含大写字母")
        if not re.search(r"[a-z]", v):
            raise ValueError("密码必须包含小写字母")
        if not re.search(r"\d", v):
            raise ValueError("密码必须包含数字")
        return v

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("两次输入的密码不一致")
        return v


class ChangePasswordSchema(BaseModel):
    old_password: str
    new_password: str
    confirm_password: str
    verify_code: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 8 or len(v) > 20:
            raise ValueError("密码长度8-20位")
        if not re.search(r"[A-Z]", v):
            raise ValueError("密码必须包含大写字母")
        if not re.search(r"[a-z]", v):
            raise ValueError("密码必须包含小写字母")
        if not re.search(r"\d", v):
            raise ValueError("密码必须包含数字")
        return v

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("两次输入的新密码不一致")
        return v


class UpdateProfileSchema(BaseModel):
    username: str

    @field_validator("username")
    @classmethod
    def validate_username(cls, v: str) -> str:
        if not re.match(r"^[a-zA-Z_][a-zA-Z0-9_]{3,15}$", v):
            raise ValueError("用户名4-16位，字母/数字/下划线，不能以数字开头")
        return v


class ChangePasswordSimpleSchema(BaseModel):
    old_password: str
    new_password: str
    confirm_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 8 or len(v) > 20:
            raise ValueError("密码长度8-20位")
        if not re.search(r"[A-Z]", v):
            raise ValueError("密码必须包含大写字母")
        if not re.search(r"[a-z]", v):
            raise ValueError("密码必须包含小写字母")
        if not re.search(r"\d", v):
            raise ValueError("密码必须包含数字")
        return v

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, v: str, info) -> str:
        if "new_password" in info.data and v != info.data["new_password"]:
            raise ValueError("两次输入的新密码不一致")
        return v


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    username: str


class UserInfoResponse(BaseModel):
    id: int
    username: str
    email: str
    avatar: Optional[str] = None
    interview_count: int = 0
    avg_score: Optional[float] = None
    highest_score: Optional[float] = None
    last_login_time: Optional[datetime] = None
    register_time: Optional[datetime] = None

    class Config:
        from_attributes = True


from typing import Optional, Union, List, Dict, Any


class ApiResponse(BaseModel):
    code: int = 0
    message: str = "success"
    data: Optional[Union[dict, list]] = None
