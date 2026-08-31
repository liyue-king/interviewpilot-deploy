# InterviewPilot 一键部署指南（Docker 全栈版）

> AI 数字面试官平台 —— 标准面试 / 简历面试 / 人事面试 三种模式，基于 LangChain 出题评分 + ES 语义复用 + RAG 检索。

本包已把 **MySQL / Redis / Elasticsearch / 后端 / 前端** 全部容器化，数据库使用**全新空库**，首次启动自动完成建表、初始化数据、创建 ES 索引，无需手工操作。

---

## 一、环境要求

| 项目 | 要求 |
|---|---|
| 操作系统 | Windows（Docker Desktop + WSL2）/ macOS / Linux |
| Docker | Docker Desktop 或 Docker Engine ≥ 24 + Compose v2 |
| 内存 | **≥ 4GB 可用**（建议 8GB；ES 占用 512MB，MySQL 约 300MB） |
| 网络 | 需能访问 Docker Hub / GitHub（构建 ES 镜像时要下载 IK 插件） |
| Linux 宿主 | 额外执行 `sudo sysctl -w vm.max_map_count=262144`（ES 要求） |

> Windows 用户建议在 Docker Desktop → Settings → Resources 里把内存调到 4GB+。

---

## 二、一键启动（三步）

```bash
# 1. 解压本包，进入目录
cd InterviewPilot

# 2. 构建并启动全部服务（首次构建需下载依赖，约 5~15 分钟）
docker compose up -d --build

# 3. 查看启动状态（等 backend 显示 ✅ 索引就绪后即可访问）
docker compose ps
docker compose logs -f backend
```

启动完成后访问：

- **前端页面**：http://localhost
- **API 文档**：http://localhost:8001/docs
- **健康检查**：http://localhost:8001/health

> 首次启动 MySQL 初始化需要 30~60 秒，backend 会等待其健康后才启动，属正常现象。

---

## 三、首次启动自动完成了什么

| 步骤 | 触发方式 | 说明 |
|---|---|---|
| MySQL 建表 | backend 启动时 `Base.metadata.create_all` | 自动创建全部数据表（users/interview_sessions/interview_questions 等） |
| 初始化数据 | `init_db_data` | 写入 3 个面试官画像 + 3 道内置题库 + 字段迁移（幂等） |
| ES 题目索引 | `ensure_question_index` | 创建 `interview_questions` 语义索引（dense_vector + IK 分词） |
| ES 简历索引 | `ensure_resume_index` | 创建 `resume_chunks` 简历分片索引 |

> 若 ES 初始化失败，后端不会崩溃，仅打印 `⚠️` 警告并降级（语义复用暂不可用）。

---

## 四、服务与端口

| 服务 | 容器内端口 | 宿主端口（可用环境变量覆盖） |
|---|---|---|
| mysql | 3306 | `${MYSQL_PORT:-3306}` |
| redis | 6379 | `${REDIS_PORT:-6379}` |
| elasticsearch | 9200 | `${ES_PORT:-9200}` |
| backend | 8001 | 8001（固定） |
| frontend | 80 | 80（固定） |

端口冲突时，在 `.env`（项目根目录，若不存在则新建）中指定：

```bash
MYSQL_PORT=3307
REDIS_PORT=6380
ES_PORT=9201
```

---

## 五、可选增强：把题库写入 ES 语义索引

系统内置题库默认只在 MySQL 中。若希望**跨简历语义复用**生效（面试题目相似度检索），执行一次回填（将题库 embedding 后写入 ES）：

```bash
docker compose exec backend python -m scripts.backfill_questions_to_es --skip-classify
```

- `--skip-classify`：跳过 LLM 分类，只做 embedding + 索引，速度快且不依赖分类模型
- 需要 `.env` 中配置有效的 `qwen_API_KEY`（Embedding 走 Qwen text-embedding-v3）
- 幂等可重复执行；Embedding API 不可用时跳过，不影响其他功能

---

## 六、密钥配置（重要）

AI 能力依赖 `backend/.env` 中的 API Key：

| 变量 | 用途 | 缺失影响 |
|---|---|---|
| `DEEPSEEK_API_KEY` | 主 LLM（出题/评分） | 面试无法出题评分 |
| `qwen_API_KEY` | 备用 LLM + Embedding | 评分降级、语义复用失效 |
| `IFLYTEK_*` / `MINERU_API_KEY` | 语音 / 简历解析 | 对应功能不可用 |

> ⚠️ **安全提醒**：`backend/.env` 内包含作者的真实密钥（SMTP 密码、DeepSeek / Qwen / MinerU / 讯飞等）。**对外分发本包前，请务必更换或删除这些密钥**，否则会造成密钥泄露与盗刷风险。替换后重启：`docker compose restart backend`。

---

## 七、常见问题

**Q1: 端口被占用，启动失败？**
改端口映射（见第四节）后重新 `docker compose up -d`。

**Q2: elasticsearch 容器反复重启？**
- Linux：先执行 `sudo sysctl -w vm.max_map_count=262144`
- 内存不足：Docker Desktop 调大内存；或编辑 `docker-compose.yml` 把 `ES_JAVA_OPTS` 的 512m 调小

**Q3: backend 日志出现 `⚠️ ES ... 索引初始化失败`？**
说明 backend 启动早于 ES 就绪（极少见），不影响核心功能。等 ES 健康后重启 backend 即可：`docker compose restart backend`。

**Q4: 想清空数据重新演示？**
```bash
docker compose down -v   # 删除数据卷，回到全新空库
docker compose up -d
```

**Q5: 怎么看所有服务状态？**
```bash
docker compose ps
docker compose logs -f backend frontend elasticsearch
```

---

## 八、目录结构

```
InterviewPilot/
├── docker-compose.yml        # 一键编排（mysql/redis/es/backend/frontend）
├── elasticsearch/
│   └── Dockerfile            # ES 镜像 + IK 中文分词插件
├── backend/                  # FastAPI 后端（含 Dockerfile、.env）
│   ├── app/                  # 核心代码（api/models/services/llm）
│   ├── scripts/              # 工具脚本（ES 题库回填等）
│   └── requirements.txt
├── frontend/                 # Vue3 前端（多阶段构建，无需本地 node）
│   ├── Dockerfile
│   ├── nginx.conf            # 静态托管 + /api 反代 + WebSocket
│   └── src/
└── 部署README.md             # 本文档
```

---

## 九、技术栈速览

- **后端**：FastAPI + SQLAlchemy 2.0 + LangChain / LangGraph 多链评分 + Elasticsearch 语义复用 + RAG 锚点检索
- **前端**：Vue3 + Vite + Pinia，Nginx 托管，支持 WebSocket 简历面试长连接
- **存储**：MySQL（权威） + Redis（缓存/状态机） + Elasticsearch（简历分片 + 题目语义索引）
