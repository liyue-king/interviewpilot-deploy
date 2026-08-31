import os
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.core.database import engine, Base
from app.core.config import settings
from app.api import user, interview, report, stats, payment, admin, assistant, resume, hr

# 导入模型以确保表被创建
from app.models import user as user_model
from app.models import interview as interview_model
from app.models import order as order_model  # 确保 Order 表被创建
from app.models import resume as resume_model  # 确保 Resume 表被创建
from app.models import hr as hr_model  # 确保 HRInterviewSession 表被创建

# 创建数据库表
Base.metadata.create_all(bind=engine)

# 初始化数据（含 interview_questions 新字段 guarded ALTER）
from app.core.database import SessionLocal
from app.core.init_data import init_db_data
db = SessionLocal()
try:
    init_db_data(db)
finally:
    db.close()

# 初始化 ES 题目语义索引（幂等，失败不阻塞启动，仅降级语义复用）
from app.services.es_question_store import ensure_question_index
try:
    ensure_question_index()
    print("✅ ES 题目语义索引已就绪")
except Exception as e:
    print(f"⚠️ ES 题目索引初始化失败（语义复用将降级）: {e}")

# 初始化 ES 简历分片索引（幂等，失败不阻塞启动，仅降级简历分片检索）
from app.services.es_store import ensure_resume_index
try:
    ensure_resume_index()
    print("✅ ES 简历分片索引已就绪")
except Exception as e:
    print(f"⚠️ ES 简历索引初始化失败（简历分片将降级为纯 MySQL）: {e}")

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



# 这是改版前的版本



# 注册路由
app.include_router(user.router)
app.include_router(interview.router)
app.include_router(report.router)
app.include_router(stats.router)
app.include_router(payment.router)
app.include_router(admin.router)
app.include_router(assistant.router)
app.include_router(resume.router)
app.include_router(hr.router)

# 挂载静态文件目录（用户头像等上传文件）
uploads_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "uploads")
os.makedirs(uploads_dir, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=uploads_dir), name="uploads")


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "InterviewPilot is running!"}



