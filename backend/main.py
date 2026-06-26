import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import engine, Base
from app.core.config import settings
from app.api import user, interview, report, stats, payment, admin, assistant

# 导入模型以确保表被创建
from app.models import user as user_model
from app.models import interview as interview_model
from app.models import order as order_model  # 确保 Order 表被创建

# 创建数据库表
Base.metadata.create_all(bind=engine)

# 初始化数据
from app.core.database import SessionLocal
from app.core.init_data import init_db_data
db = SessionLocal()
try:
    init_db_data(db)
finally:
    db.close()

app = FastAPI(
    title="InterviewPilot API",
    description="AI数字面试官平台后端API",
    version="1.0.0",
)

# 初始化语音和AI服务
from app.services.iflytek import init_iflytek_service
from app.services.deepseek import init_deepseek_service

if settings.IFLYTEK_APP_ID and settings.IFLYTEK_API_KEY and settings.IFLYTEK_API_SECRET:
    init_iflytek_service(
        app_id=settings.IFLYTEK_APP_ID,
        api_secret=settings.IFLYTEK_API_SECRET,
        api_key=settings.IFLYTEK_API_KEY,
    )
    print("✅ 科大讯飞语音服务已初始化")

if settings.DEEPSEEK_API_KEY:
    init_deepseek_service(
        api_key=settings.DEEPSEEK_API_KEY,
        base_url=settings.DEEPSEEK_BASE_URL,
        model=settings.DEEPSEEK_MODEL,
    )
    print(f"✅ DeepSeek AI服务已初始化 (模型: {settings.DEEPSEEK_MODEL})")
else:
    print("⚠️ DeepSeek API Key未配置，评分回退将不可用")

# 初始化Dify客户端
from app.services.dify import init_dify_client

init_dify_client(base_url=settings.DIFY_BASE_URL)
print(f"✅ Dify客户端已初始化 (base_url: {settings.DIFY_BASE_URL})")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(user.router)
app.include_router(interview.router)
app.include_router(report.router)
app.include_router(stats.router)
app.include_router(payment.router)
app.include_router(admin.router)
app.include_router(assistant.router)


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "InterviewPilot is running!"}



