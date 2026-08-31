# ══════════════════════════════════════════════════════
# InterviewPilot — 后端 Dockerfile
# ══════════════════════════════════════════════════════

FROM python:3.12-slim

WORKDIR /app

# 系统依赖：使用清华源加速 apt，安装 ffmpeg（Edge-TTS 转 WAV）
RUN sed -i 's|http://deb.debian.org|https://mirrors.tuna.tsinghua.edu.cn|g' /etc/apt/sources.list.d/*.sources /etc/apt/sources.list 2>/dev/null; \
    apt-get update && apt-get install -y --no-install-recommends ffmpeg && \
    rm -rf /var/lib/apt/lists/*

# 安装 Python 依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

COPY . .

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
