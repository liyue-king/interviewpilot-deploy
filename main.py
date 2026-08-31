import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.database import engine, Base
from app.core.config import settings
from app.api import user, interview, report, stats, payment

# 导入模型以确保表被创建
from app.models import user as user_model
from app.models import interview as interview_model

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


@app.get("/health")
def health_check():
    return {"status": "ok", "message": "InterviewPilot is running!"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=settings.DEBUG)
