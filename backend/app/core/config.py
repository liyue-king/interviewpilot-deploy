import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

class Settings:
    ENV = os.getenv("ENV", "development")
    DEBUG = os.getenv("DEBUG", "True") == "True"

    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    JWT_EXPIRE_DAYS = int(os.getenv("JWT_EXPIRE_DAYS", "7"))

    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("MYSQL_PORT", "3306"))
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "123456")
    MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "interviewpilot")

    @property
    def DATABASE_URL(self):
        return f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}?charset=utf8mb4&use_unicode=1"

    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
    REDIS_DB = int(os.getenv("REDIS_DB", "0"))

    AI_API_URL = os.getenv("AI_API_URL", "")
    AI_API_KEY = os.getenv("AI_API_KEY", "")
    AI_MODEL = os.getenv("AI_MODEL", "generalv3.5")
    AI_TIMEOUT = int(os.getenv("AI_TIMEOUT", "10"))

    # 科大讯飞语音配置
    IFLYTEK_APP_ID = os.getenv("IFLYTEK_APP_ID", "")
    IFLYTEK_API_SECRET = os.getenv("IFLYTEK_API_SECRET", "")
    IFLYTEK_API_KEY = os.getenv("IFLYTEK_API_KEY", "")

    # Ollama AI配置
    OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:7b")

    # DeepSeek AI配置
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
    DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

    # ── LLM 抽象层（LangChain 驱动，替代 Dify 工作流） ──
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "deepseek")  # deepseek / openai / ollama
    USE_LANGCHAIN = os.getenv("USE_LANGCHAIN", "False") == "True"  # 总开关：出题/评分走 LangChain

    # OpenAI（备用 provider）
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

    # Qwen3.7（阿里通义千问，DeepSeek 不可用时自动回退）
    QWEN_API_KEY = os.getenv("qwen_API_KEY", "")  # 兼容 .env 中小写 qwen
    QWEN_BASE_URL = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    QWEN_MODEL = os.getenv("QWEN_MODEL", "qwen-plus")

    # ── 语音服务（替换科大讯飞） ──
    TTS_PROVIDER = os.getenv("TTS_PROVIDER", "edge")  # edge / cosyvoice / volcengine
    STT_PROVIDER = os.getenv("STT_PROVIDER", "whisper")  # whisper / funasr / iflytek
    EDGE_TTS_VOICE = os.getenv("EDGE_TTS_VOICE", "zh-CN-XiaoxiaoNeural")
    COSYVOICE_BASE_URL = os.getenv("COSYVOICE_BASE_URL", "http://localhost:8001")
    VOLCENGINE_TTS_APP_ID = os.getenv("VOLCENGINE_TTS_APP_ID", "")
    VOLCENGINE_TTS_TOKEN = os.getenv("VOLCENGINE_TTS_TOKEN", "")
    VOLCENGINE_TTS_CLUSTER = os.getenv("VOLCENGINE_TTS_CLUSTER", "")

    # ── 简历面试模块 ──
    RESUME_QUESTION_COUNT = int(os.getenv("RESUME_QUESTION_COUNT", "8"))  # 每份简历提取题目数
    INTERVIEW_PASS_SCORE = float(os.getenv("INTERVIEW_PASS_SCORE", "70"))  # >= 合格，进入下一题
    INTERVIEW_FAIL_SCORE = float(os.getenv("INTERVIEW_FAIL_SCORE", "45"))  # < 答不上来，直接下一题(不追问)
    INTERVIEW_MAX_FOLLOWUP = int(os.getenv("INTERVIEW_MAX_FOLLOWUP", "2"))  # 每题最多追问次数
    INTERVIEW_SKIP_SCORE = float(os.getenv("INTERVIEW_SKIP_SCORE", "30"))  # 主动跳过题的计分

    # ── 人事面试模块 ──
    HR_DEFAULT_COMPANY = os.getenv("HR_DEFAULT_COMPANY", "数智未来科技有限公司")
    HR_DEFAULT_POSITION = os.getenv("HR_DEFAULT_POSITION", "通用岗位")
    HR_QUESTION_COUNT = int(os.getenv("HR_QUESTION_COUNT", "6"))  # HR 面试题数
    HR_READING_SECONDS = int(os.getenv("HR_READING_SECONDS", "300"))  # 公司介绍阅读倒计时(秒)
    HR_INTRO_MAX_TOKENS = int(os.getenv("HR_INTRO_MAX_TOKENS", "1024"))

    # ── MinerU 文档解析（替代 pypdf，专业 PDF 识别） ──
    MINERU_API_KEY = os.getenv("MINERU_API_KEY", "")
    MINERU_BASE_URL = os.getenv("MINERU_BASE_URL", "https://mineru.net/api/v4/extract/task")

    # ── Elasticsearch（简历分片存储与检索） ──
    ES_HOST = os.getenv("ES_HOST", "http://192.168.138.134:9200")
    ES_INDEX = os.getenv("ES_INDEX", "resume_chunks")

    # ── Embedding（题目语义向量化，Qwen DashScope OpenAI 兼容接口） ──
    # DeepSeek 无 embedding 接口，统一走 Qwen text-embedding-v3（复用 QWEN_API_KEY / QWEN_BASE_URL）。
    EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "qwen")  # qwen / ollama / openai
    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-v3")
    EMBEDDING_DIM = int(os.getenv("EMBEDDING_DIM", "1024"))  # 必须与模型原生输出维度一致（Qwen v3 默认 1024）
    EMBEDDING_OLLAMA_MODEL = os.getenv("EMBEDDING_OLLAMA_MODEL", "nomic-embed-text")
    EMBEDDING_BATCH_SIZE = int(os.getenv("EMBEDDING_BATCH_SIZE", "32"))

    # ── ES 语义题目检索（跨简历题目语义复用） ──
    ES_QUESTION_INDEX = os.getenv("ES_QUESTION_INDEX", "interview_questions")
    ES_SIMILARITY_THRESHOLD = float(os.getenv("ES_SIMILARITY_THRESHOLD", "0.85"))  # 余弦相似度阈值
    ES_MAX_SIMILAR_RESULTS = int(os.getenv("ES_MAX_SIMILAR_RESULTS", "5"))
    ES_MIN_QUESTIONS = int(os.getenv("ES_MIN_QUESTIONS", "6"))  # 题目数低于此值触发语义补充
    ES_SUPPLEMENT_ENABLED = os.getenv("ES_SUPPLEMENT_ENABLED", "True") == "True"  # 语义补充总开关
    ES_QUESTION_REUSE_ENABLED = os.getenv("ES_QUESTION_REUSE_ENABLED", "True") == "True"  # 语义复用总开关

    # ── LangGraph 多链评分（多智能体并行评分，替代单次大 prompt）──
    # 关闭时评分走旧 ScoringChain 单次调用；开启走 10 节点评分图（证据抽取→4维并行→加权汇总→质量门→深度审查）。
    SCORING_GRAPH_ENABLED = os.getenv("SCORING_GRAPH_ENABLED", "False") == "True"  # 评分总开关（灰度，默认关）
    SCORE_RAG_ANCHOR_ENABLED = os.getenv("SCORE_RAG_ANCHOR_ENABLED", "True") == "True"  # 评分锚点 RAG 检索（best-effort，ES 离线自动降级空锚点）
    SCORE_ANCHOR_TOP_K = int(os.getenv("SCORE_ANCHOR_TOP_K", "3"))  # 评分锚点检索数
    SCORE_DEEP_REVIEW_ENABLED = os.getenv("SCORE_DEEP_REVIEW_ENABLED", "True") == "True"  # 质量门触发深度审查
    SCORE_SPREAD_THRESHOLD = float(os.getenv("SCORE_SPREAD_THRESHOLD", "25"))  # 维度分极差触发深度审查阈值
    SCORE_BORDER_ZONE = (55, 75)  # 决策敏感带（综合分落此区间触发深度审查）
    SYNTHESIZE_LLM = os.getenv("SYNTHESIZE_LLM", "True") == "True"  # 汇总阶段是否用 LLM 生成 feedback/追问（关闭则纯规则拼接）

    # Dify AI工作流配置
    DIFY_BASE_URL = os.getenv("DIFY_BASE_URL", "https://api.dify.ai/v1")
    DIFY_INTERVIEW_API_KEY = os.getenv("DIFY_INTERVIEW_API_KEY", "")
    DIFY_SCORING_API_KEY = os.getenv("DIFY_SCORING_API_KEY", "")
    DIFY_CHAT_API_KEY = os.getenv("DIFY_CHAT_API_KEY", "")

    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",")

    # SMTP邮箱配置
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.qq.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM = os.getenv("SMTP_FROM", "")

    # 支付宝沙箱配置
    ALIPAY_APP_ID = os.getenv("ALIPAY_APP_ID", "9021000165600064")
    ALIPAY_PRIVATE_KEY_PATH = os.getenv("ALIPAY_PRIVATE_KEY_PATH", "keys/app_private_key.pem")
    ALIPAY_PUBLIC_KEY_PATH = os.getenv("ALIPAY_PUBLIC_KEY_PATH", "keys/alipay_public_key.pem")
    ALIPAY_GATEWAY_URL = os.getenv("ALIPAY_GATEWAY_URL", "https://openapi-sandbox.dl.alipaydev.com/gateway.do")
    ALIPAY_NOTIFY_URL = os.getenv("ALIPAY_NOTIFY_URL", "http://localhost:8001/api/v1/pay/notify")
    ALIPAY_RETURN_URL = os.getenv("ALIPAY_RETURN_URL", "http://localhost:5173/orders")

    # 支付宝沙箱买家账号（用于测试）
    ALIPAY_USER_ID = os.getenv("ALIPAY_USER_ID", "2088722102597409")

settings = Settings()
