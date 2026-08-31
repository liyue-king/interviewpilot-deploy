# InterviewPilot — AI 数字面试官平台

基于 **LLM + RAG + 语音交互** 的 AI 模拟面试系统,支持 **标准面试 / 简历面试 / 人事面试** 三种模式,提供出题、追问、多维评分、面试报告全流程能力。

## 核心特性

- **三种面试模式**
  - 标准面试:按岗位/难度/面试官画像出题
  - 简历面试:解析 PDF/DOCX 简历 → LLM 提取岗位与题目 → 语音对话逐题追问
  - 人事面试:公司介绍 + 脱稿介绍 + 人事问答
- **RAG 语义复用**:题目与简历分片存入 Elasticsearch,基于 Qwen `text-embedding-v3` 向量 + kNN 检索,跨简历复用相似题目(相似度 + 热度混合排序、时间衰减、质量自动降权)
- **LangGraph 多链评分**:证据抽取 → 4 维并行评分 → 加权汇总 → 质量门 → 深度审查的 10 节点评分图,异常自动降级
- **语音交互**:Edge-TTS 朗读 + 语音识别,支持讯飞/火山引擎等切换
- **业务闭环**:用户/订单/支付(支付宝沙箱)/报告/管理后台

## 技术栈

| 层 | 技术 |
|---|---|
| 前端 | Vue3 + Vite + Element Plus + Pinia + ECharts(Nginx 托管) |
| 后端 | FastAPI + SQLAlchemy 2.0 + LangChain / LangGraph + WebSocket |
| 存储 | MySQL(权威) + Redis(缓存/会话) + Elasticsearch 8.15(向量检索,内置 IK 分词) |
| LLM | DeepSeek(主) + Qwen(备/Embedding),可切 Ollama/OpenAI |
| 部署 | Docker Compose 一键编排,多阶段构建 |

## 快速开始(Docker 一键部署)

前置要求:

- Docker Engine ≥ 24 + Compose v2
- 内存 ≥ 4GB(ES 占用 512MB heap)
- Linux 宿主需执行:`sudo sysctl -w vm.max_map_count=262144`
- 可访问 Docker Hub / GitHub(ES 镜像需下载 IK 插件;国内可改用 `https://get.infini.cloud/es/analysis-ik/8.15.3` 镜像源)

```bash
# 1. 克隆并配置密钥
git clone https://github.com/liyue-king/interviewpilot-deploy.git
cd interviewpilot-deploy
cp backend/.env.example backend/.env   # 填入 DEEPSEEK_API_KEY / qwen_API_KEY 等

# 2. 构建并启动(首次约 5~15 分钟,自动建表 + 初始化数据 + 建 ES 索引)
docker compose up -d --build

# 3. 等待 backend 显示索引就绪后访问
docker compose ps
docker compose logs -f backend
```

启动后访问:

- 前端页面:http://localhost
- API 文档:http://localhost:8001/docs
- 健康检查:http://localhost:8001/health

> 首次启动 MySQL 初始化需 30~60 秒,backend 会等其健康后启动,属正常现象。

### 面试题 RAG 入库

内置题库/历史题目默认只在 MySQL,需执行一次回填脚本(幂等,可重复):

```bash
docker compose exec backend python -m scripts.backfill_questions_to_es --skip-classify
```

- 简历上传时产出的题目会自动写入 ES 语义索引(后台线程 best-effort)
- `--skip-classify` 跳过 LLM 分类,只做 embedding + 索引;需配置 `qwen_API_KEY`

## 本地开发

```bash
# 后端(需本地 MySQL/Redis,ES 可选,缺失自动降级)
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8001

# 前端
cd frontend
npm ci
npm run dev
```

## 配置说明

| 变量 | 用途 | 缺失影响 |
|---|---|---|
| `DEEPSEEK_API_KEY` | 主 LLM(出题/评分) | 面试无法出题评分 |
| `qwen_API_KEY` | 备用 LLM + Embedding | 评分降级、语义复用失效 |
| `IFLYTEK_*` / `MINERU_API_KEY` | 语音 / 简历解析 | 对应功能不可用 |
| `SMTP_*` | 邮箱验证码 | 注册/找回密码不可用 |
| `ALIPAY_*` | 支付(沙箱) | 支付功能不可用 |

> 部署前请务必替换 `SECRET_KEY` 与各 API Key;`backend/.env` 已被 gitignore,不会入库。

## 目录结构

```
├── docker-compose.yml      # 一键编排(mysql/redis/es/backend/frontend)
├── elasticsearch/          # ES 镜像 + IK 中文分词插件
├── backend/                # FastAPI 后端(含 Dockerfile、.env.example)
│   ├── app/                # api / models / services / llm(链 + LangGraph 评分图)
│   └── scripts/            # ES 题库回填等工具脚本
├── frontend/               # Vue3 前端(多阶段构建)
├── docs/                   # 业务流程/需求/技术文档
├── 开发文档/               # 需求分析/系统设计/任务分配
└── 部署README.md           # 详细部署指南
```

## 文档

- [部署指南](部署README.md)
- [业务流程](docs/01_业务流程文档.md)
- [技术实现讲解](docs/03_技术实现讲解文档.md)
- [ES 语义复用方案](docs/ES语义复用题目优化方案.md)
- [面试出题评分核心流程改造方案](docs/面试出题评分核心流程改造方案.md)

## License

[MIT](LICENSE)