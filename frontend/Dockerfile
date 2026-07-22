# ══════════════════════════════════════════════════════
# InterviewPilot — 前端 Dockerfile（多阶段构建）
# ══════════════════════════════════════════════════════

# ── 阶段 1: Node 构建 ─────────────────────────────────
FROM node:22-alpine AS builder

WORKDIR /app
COPY package*.json ./
ENV NPM_CONFIG_REGISTRY=https://registry.npmmirror.com
RUN npm ci
COPY . .

ARG VITE_API_BASE_URL=/api/v1
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

RUN npm run build

# ── 阶段 2: Nginx 运行 ───────────────────────────────
FROM nginx:1.27-alpine

RUN rm -f /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
