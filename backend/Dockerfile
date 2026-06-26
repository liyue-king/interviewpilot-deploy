# ══════════════════════════════════════════════════════
# InterviewPilot — 后端 Dockerfile
# ══════════════════════════════════════════════════════

FROM python:3.12-slim

WORKDIR /app

# 安装依赖（pymysql 是纯 Python 实现，无需系统库）
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY . .

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
