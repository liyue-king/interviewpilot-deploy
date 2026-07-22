# ══════════════════════════════════════════════════════
# InterviewPilot — 后端 Dockerfile
# ══════════════════════════════════════════════════════

FROM python:3.12-slim

WORKDIR /app

# 系统依赖：ffmpeg 用于 Edge-TTS 的 MP3→WAV 转换
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && \
    rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY . .

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
