# ES 语义复用题目优化方案

> 问题：MySQL 仅支持 file_hash 精确匹配，无法实现「不同简历、相似岗位」的题目语义复用。当某份简历 LLM 提取的题目不足时，用户面试不充分且无兜底。
> 目标：在保持 MySQL 权威存储的前提下，引入 ES 向量检索层，实现跨简历的语义相似题目复用。

---

## 一、问题根因分析

当前题目复用链路：

```
简历上传 → SHA256 计算 file_hash
  ├── file_hash + difficulty 精确命中 → 直接复用（零 LLM，跨用户共享）
  └── 未命中 → LLM 实时生成 → 存入 MySQL interview_questions
```

**核心矛盾**：
- 同一份简历（相同 file_hash）才会复用 → 覆盖面极窄
- 不同用户的简历即使内容高度相似（如同岗位、同技术栈），也无法复用
- 题目不够时**直接报错** `ValueError("该简历尚未提取面试题")`，没有任何兜底

**具体痛点场景**：

| 场景 | 现状 | 后果 |
|------|------|------|
| A 上传「Java 后端 3 年」简历 | LLM 生成 8 道题 | 正常 |
| B 上传「Java 后端 3 年」简历（不同排版） | file_hash 不同 → LLM 重新生成 | 浪费 token，且可能生成质量波动 |
| C 上传简历，LLM 只提取到 3 道题 | 题目不够 → 面试草草结束或报错 | 面试不充分 |
| D 上传「Go 后端 2 年」简历 | 与 Java 岗位部分知识点重叠 | 完全无法复用 Java 相关通用题 |

---

## 二、总体架构设计

```
                        ┌─────────────────────┐
                        │   MySQL (权威层)      │
                        │ interview_questions  │
                        │ + resumes            │
                        │ + embedding_hash     │
                        └──────┬──────────────┘
                               │ 双写（同步）
                               ▼
                        ┌─────────────────────┐
                        │  ES (检索层)          │
                        │ interview_questions  │
                        │ + embedding_vector   │
                        │ + category / tags    │
                        └──────┬──────────────┘
                               │
                    语义相似度检索（kNN）
                               │
                               ▼
               ┌───────────────────────────────┐
               │  QuestionReuseService (新增)   │
               │  - 通用题跨用户直接复用         │
               │  - 个性化题仅复用题目、重新生成答案│
               │  - 相似度阈值控制               │
               └───────────────────────────────┘
```

**核心原则**：
1. **MySQL 永远是权威数据源**，ES 只负责检索
2. **双写同步**：题目生成后同时写入 MySQL + ES，不一致时以 MySQL 为准
3. **渐进式引入**：先做 MVP（通用题跨用户复用），再扩展个性化题目

---

## 三、分阶段实施计划

### 阶段一：基础设施（embedding + ES 索引）

**预计工作量**：1-2 天

#### 3.1.1 Embedding 模型选型

| 方案 | 优点 | 缺点 | 推荐度 |
|------|------|------|--------|
| **DeepSeek Embedding** | 与现有 LLM 统一，API 稳定 | 需额外付费 | ★★★★★ |
| Qwen Embedding (`text-embedding-v3`) | 中文效果好，便宜 | 多一个 provider 依赖 | ★★★★ |
| 本地 Ollama (`nomic-embed-text`) | 零成本，离线可用 | 质量略低，需 GPU | ★★★ |
| **sentence-transformers 本地** | 可控性强，可微调 | 需管理模型文件 | ★★★ |

**推荐**：**DeepSeek Embedding**（`deepseek-chat` 同一 API key，减少依赖）或 **Qwen `text-embedding-v3`**（性价比高，中文 embedding 质量好）。

降级链：`DeepSeek Embedding → Qwen Embedding → 本地 Ollama embedding`

#### 3.1.2 新增配置项

```python
# config.py 新增
EMBEDDING_PROVIDER = "deepseek"    # deepseek / qwen / ollama
EMBEDDING_MODEL = "deepseek-chat"  # 或用专用 embedding 模型
EMBEDDING_DIM = 1536               # 向量维度（取决于模型）
ES_QUESTION_INDEX = "interview_questions"  # 新 ES 索引名
ES_SIMILARITY_THRESHOLD = 0.85     # 相似度阈值
ES_MAX_SIMILAR_RESULTS = 5         # 最多返回相似题目数
```

#### 3.1.3 ES 索引设计

```json
{
  "index": "interview_questions",
  "settings": {
    "number_of_shards": 2,
    "number_of_replicas": 1
  },
  "mappings": {
    "properties": {
      "question_id":      { "type": "long" },
      "category":         { "type": "keyword" },
      "subcategory":      { "type": "keyword" },
      "stem":             { "type": "text", "analyzer": "ik_max_word" },
      "reference_answer": { "type": "text", "analyzer": "ik_max_word" },
      "difficulty":       { "type": "keyword" },
      "question_type":    { "type": "keyword" },
      "position":         { "type": "keyword" },
      "tags":             { "type": "keyword" },
      "embedding_vector": {
        "type": "dense_vector",
        "dims": 1536,
        "index": true,
        "similarity": "cosine"
      },
      "source_resume_id": { "type": "long" },
      "is_generic":       { "type": "boolean" },
      "usage_count":      { "type": "integer" },
      "create_time":      { "type": "date" }
    }
  }
}
```

**字段说明**：

| 字段 | 用途 |
|------|------|
| `question_id` | MySQL 主键，作为 ES `_id` 去重 |
| `stem` | 题目正文，同时建 text 索引支持全文检索兜底 |
| `embedding_vector` | 1536 维 dense_vector，cosine 相似度 |
| `question_type` | 题型分类：`generic`（通用）/ `personalized`（个性化） |
| `tags` | LLM 提取的技术标签，如 `["Java", "Spring", "MySQL"]` |
| `is_generic` | 是否可跨用户共享答案 |
| `usage_count` | 被复用次数，用于热度排序 |

#### 3.1.4 新增 Embedding 工具类

```python
# backend/app/llm/embedding.py（新增文件）
class EmbeddingService:
    """统一的 embedding 服务，支持多 provider 降级"""
    
    def embed(self, text: str) -> list[float]:
        """单条文本 embedding"""
        
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """批量 embedding（ES bulk index 用）"""
```

### 阶段二：题目分类 + ES 写入（MVP 核心）

**预计工作量**：1-2 天

#### 3.2.1 题目分类逻辑

在 `ResumeQuestionsChain.extract()` 生成的每道题上，增加**题型分类**：

```
LLM 出题时同时输出：
{
  "questions": [
    {
      "category": "Java基础",
      "stem": "请解释Java中HashMap的实现原理",
      "reference_answer": "...",
      "difficulty": "中级",
      "question_type": "generic",    ← 新增
      "tags": ["Java", "HashMap", "数据结构"]
    },
    {
      "category": "项目经验",
      "stem": "你在XX项目中遇到的XX问题如何解决的",
      "reference_answer": "...", 
      "difficulty": "中级",
      "question_type": "personalized", ← 新增（含简历特定信息）
      "tags": ["项目经验"]
    }
  ]
}
```

**分类规则**（Prompt 中指定）：

| question_type | 定义 | 答案复用策略 |
|---------------|------|-------------|
| `generic` | 通用技术题，如「什么是 Redis 持久化」 | 可跨用户直接复用题+答案 |
| `personalized` | 个性化题，涉及简历特定经历/项目 | 仅复用题目，答案需重新生成 |

**分类提示词植入**：修改 `ResumeQuestionsChain` 的 prompt，要求 LLM 同时输出题型分类和标签。

#### 3.2.2 ES 写入时机

在 `ResumeService.process_upload()` 中，LLM 生成题目并写入 MySQL 后，**同步写入 ES**：

```python
# resume.py process_upload() 中的新增逻辑
async def _index_questions_to_es(questions: list[InterviewQuestion], resume: Resume):
    """将题目和答案索引到 ES（含 embedding）"""
    texts = [q.stem for q in questions]
    embeddings = embedding_service.embed_batch(texts)
    
    docs = []
    for q, emb in zip(questions, embeddings):
        docs.append({
            "_index": ES_QUESTION_INDEX,
            "_id": str(q.id),  # 用 MySQL ID 去重
            "_source": {
                "question_id": q.id,
                "category": q.category,
                "stem": q.stem,
                "reference_answer": q.reference_answer,
                "difficulty": q.difficulty,
                "question_type": q.question_type,
                "position": resume.position,
                "tags": q.tags,
                "embedding_vector": emb,
                "source_resume_id": resume.id,
                "is_generic": q.question_type == "generic",
                "usage_count": 0,
                "create_time": datetime.utcnow().isoformat()
            }
        })
    
    # bulk 写入，question_id 去重（相同 ID 覆盖更新）
    es_helpers.bulk(es_client, docs)
```

**同步 vs 异步抉择**：
- **推荐异步**（后台线程，与现有 `store_resume_chunks` 一致）
- embedding API 调用 + ES bulk 写入约 100-500ms，不阻塞用户上传响应

#### 3.2.3 历史题目回填

提供一次性脚本，将 MySQL 中已有的 `interview_questions` 批量回填到 ES：

```python
# scripts/backfill_questions_to_es.py
async def backfill():
    """历史数据回填：读取 MySQL → 计算 embedding → 写入 ES"""
    questions = db.query(InterviewQuestion).all()
    for batch in chunk(questions, 50):
        embeddings = embedding_service.embed_batch([q.stem for q in batch])
        # bulk index...
```

回填时需要 LLM 对历史题目补充 `question_type` 和 `tags`（批量调用一次 LLM 分类）。

---

### 阶段三：语义检索 + 兜底逻辑（核心功能）

**预计工作量**：2-3 天

#### 3.3.1 语义检索服务

```python
# backend/app/services/question_search.py（新增文件）
class QuestionSearchService:
    """基于 ES 的语义题目检索"""
    
    async def search_similar(
        self,
        query_text: str,
        difficulty: str = None,
        position: str = None,
        question_type: str = "generic",  # 默认只搜通用题
        min_score: float = 0.85,
        top_k: int = 5,
        exclude_ids: list[int] = None    # 排除已有的题目
    ) -> list[dict]:
        """
        语义检索相似题目
        
        策略：
        1. 先做 kNN 向量检索
        2. 叠加 filter（difficulty / position / question_type）
        3. 混合排序（向量相似度 70% + 复用热度 30%）
        """
```

**检索脚本模板**（ES kNN query）：

```json
{
  "knn": {
    "field": "embedding_vector",
    "query_vector": [0.12, -0.34, ...],
    "k": 10,
    "num_candidates": 100,
    "filter": [
      { "term": { "difficulty": "中级" } },
      { "term": { "is_generic": true } }
    ]
  },
  "_source": ["question_id", "stem", "reference_answer", "category", "tags", "usage_count"]
}
```

#### 3.3.2 兜底逻辑改造

修改 `resume_interview.py` 的 `_load_questions()`，在三级加载全部失败后增加**第四级：ES 语义检索兜底**：

```python
# resume_interview.py _load_questions() 改造

async def _load_questions(self, resume_id: int) -> list[dict]:
    # ---- 现有三级加载（不变）----
    # ① Redis 缓存
    # ② MySQL 按 question_ids
    # ③ ES 简历分片 → LLM 重新提取
    
    # ---- 新增第四级：ES 语义检索兜底 ----
    if not questions:
        logger.warning(f"三级加载均失败，启用 ES 语义检索兜底")
        questions = await self._load_from_es_similar(
            resume=resume,
            original_text=self._get_resume_text(resume_id),
            required_count=8  # 目标题目数
        )
    
    # ---- 新增：题目补充（数量不足时） ----
    if len(questions) < MIN_QUESTIONS:
        logger.info(f"当前题目数 {len(questions)} < 最低要求 {MIN_QUESTIONS}，尝试语义补充")
        supplement = await self._supplement_questions(
            existing_questions=questions,
            resume_context=resume,
            required_count=MIN_QUESTIONS - len(questions)
        )
        questions.extend(supplement)
    
    return questions
```

#### 3.3.3 题目补充策略

```python
async def _supplement_questions(
    self,
    existing_questions: list[dict],
    resume_context: Resume,
    required_count: int
) -> list[dict]:
    """
    从 ES 语义检索补充题目
    
    策略优先级：
    1. 相同 position + 相同 difficulty → 直接复用（含答案）
    2. 相同 position + 不同 difficulty → 复用题目，LLM 改写答案难度
    3. 相似 position + 相同 difficulty → 复用题目，LLM 微调答案
    4. 通用技术标签匹配 → 仅复用题目，LLM 生成新答案
    """
    existing_ids = [q.get("question_id") for q in existing_questions]
    existing_categories = {q.get("category") for q in existing_questions}
    
    # 用简历文本或已有题目的平均 embedding 作为查询向量
    query_text = resume_context.raw_text or " ".join(
        q.get("stem", "") for q in existing_questions
    )
    query_vector = embedding_service.embed(query_text)
    
    supplements = []
    
    # 第一轮：严格匹配（同 position + difficulty + generic）
    candidates = await question_search.search_similar(
        query_vector=query_vector,
        difficulty=resume_context.difficulty,
        position=resume_context.position,
        question_type="generic",
        min_score=0.88,
        top_k=required_count * 2,
        exclude_ids=existing_ids
    )
    
    for c in candidates:
        if c["category"] not in existing_categories:
            supplements.append({
                "question_id": c["question_id"],
                "category": c["category"],
                "stem": c["stem"],
                "reference_answer": c["reference_answer"],
                "difficulty": c["difficulty"],
                "source": "es_semantic_reuse"
            })
            existing_categories.add(c["category"])
            if len(supplements) >= required_count:
                break
    
    # 第二轮：放宽条件（仅 position + generic）
    if len(supplements) < required_count:
        remaining = required_count - len(supplements)
        more_candidates = await question_search.search_similar(
            query_vector=query_vector,
            position=resume_context.position,
            question_type="generic",
            min_score=0.82,
            top_k=remaining * 2,
            exclude_ids=existing_ids + [s["question_id"] for s in supplements]
        )
        # ... 同上逻辑追加 ...
    
    # 第三轮：仅 generic，无其他限制（最后兜底）
    if len(supplements) < required_count:
        remaining = required_count - len(supplements)
        fallback = await question_search.search_similar(
            query_vector=query_vector,
            question_type="generic",
            min_score=0.78,
            top_k=remaining,
            exclude_ids=existing_ids + [s["question_id"] for s in supplements]
        )
        # ... 追加 ...
    
    # 更新 usage_count
    for s in supplements:
        if "question_id" in s:
            await question_search.increment_usage(s["question_id"])
    
    return supplements[:required_count]
```

#### 3.3.4 降级链总览

```
_resume_interview._load_questions()
    │
    ├── ① Redis 缓存 (ri:resume:{id}:questions)
    │     ├── 命中 → 返回
    │     └── 未命中 ↓
    │
    ├── ② MySQL (interview_questions 按 resume.question_ids)
    │     ├── 有结果 → 写 Redis → 返回
    │     └── 无结果 ↓
    │
    ├── ③ ES 简历分片重建 (resume_chunks → 拼接文本 → LLM 重新出题)
    │     ├── 成功 → 持久化 MySQL + Redis → 返回
    │     └── 失败 ↓
    │
    ├── ④【新增】ES 语义检索兜底 (question_search.search_similar)
    │     ├── 同 position + difficulty → 复用
    │     ├── 同 position → 复用
    │     └── 通用技术标签 → 复用题目 + 重构答案
    │
    └── ⑤ 最终降级：降级为常规面试模式
          └── 从 interview_questions 表按 category + difficulty 取通用题
```

### 阶段四：个性化题目跨用户复用（进阶）

**预计工作量**：1-2 天

个性化题目（`question_type = "personalized"`）不能直接复用答案，但可以**复用题目框架 + LLM 基于当前简历重新生成答案**：

```python
async def _adapt_personalized_question(
    self,
    question_stem: str,
    target_resume_text: str,
    original_answer: str
) -> str:
    """
    个性化题目适配：
    - 保留题目结构（如「在 XX 项目中如何处理 XX」）
    - 用目标用户的简历信息替换原答案中的特定内容
    - 通过 LLM 重新生成适配答案
    """
    prompt = f"""
    以下是一道面试题及其参考答案，但参考答案是基于另一个候选人的简历。
    
    题目：{question_stem}
    原参考答案：{original_answer}
    
    目标候选人简历：
    {target_resume_text}
    
    请基于目标候选人的简历，重新生成这道题的参考答案。
    保持题目结构不变，但答案中的项目信息、技术栈、数据等需要替换为目标候选人的实际经历。
    """
    return await llm.ainvoke(prompt)
```

---

## 四、题目质量控制

### 4.1 复用题目质量追踪

```python
# MySQL 新增表：question_reuse_stats
class QuestionReuseStats(Base):
    __tablename__ = "question_reuse_stats"
    id = Column(BigInteger, primary_key=True)
    question_id = Column(BigInteger, ForeignKey("interview_questions.id"))
    
    reuse_count = Column(Integer, default=0)        # 被复用次数
    avg_score = Column(Float, default=0.0)          # 复用后的平均得分
    positive_feedback_rate = Column(Float, default=0.0)  # 正面反馈率（得分 >= 60）
    
    last_reused_at = Column(DateTime)
    quality_flag = Column(String(20), default="good")  # good / warning / bad
```

**自动降权机制**：
- `positive_feedback_rate < 0.4` → 降低该题在 ES 检索中的权重
- `positive_feedback_rate < 0.2` → 标记 `quality_flag = "bad"`，ES 检索时过滤掉

### 4.2 题目新鲜度控制

ES 检索排序中加入**时间衰减因子**：
- 最近 7 天的题目权重 ×1.0
- 7-30 天的 ×0.9
- 30-90 天的 ×0.7

---

## 五、实施路线图

```
Week 1: 基础设施
├── Day 1-2: Embedding 服务（多 provider 降级）
├── Day 2-3: ES 索引创建 + ES 写入服务
├── Day 3-4: 历史题目回填脚本
└── Day 4-5: 单元测试 + 集成测试

Week 2: 核心功能
├── Day 1-2: 题目分类（LLM prompt 改造）
├── Day 2-3: 语义检索服务（QuestionSearchService）
├── Day 3-4: 兜底逻辑改造（_load_questions 第四级）
└── Day 4-5: 端到端测试 + 性能测试

Week 3: 进阶 + 上线
├── Day 1-2: 个性化题目适配
├── Day 2-3: 质量追踪机制
├── Day 3-4: 监控告警 + 降级开关
└── Day 5: 灰度上线 + 观察
```

---

## 六、风险与对策

| 风险 | 影响 | 对策 |
|------|------|------|
| Embedding API 延迟高 | 面试启动变慢 | 异步写入 + 本地缓存热门 embedding |
| ES 不可用 | 检索失败 | 降级为 MySQL 全文检索 LIKE 匹配 |
| 复用题目质量差 | 面试效果下降 | 质量追踪 + 自动降权 + 人工抽查 |
| LLM 分类不准 | 个性化题被错误复用 | 人工审核样本 + Prompt 迭代 |
| 向量维度不匹配 | ES 索引创建失败 | 配置化 EMBEDDING_DIM，启动时校验 |

---

## 七、成功指标

- [ ] 题库复用率从当前的 `<5%` 提升到 `>40%`（通用题跨简历复用）
- [ ] 题目不足场景从「报错」降为「零」
- [ ] 语义检索平均延迟 `< 200ms`
- [ ] 复用题目的平均得分不低于新生成题目的 90%
- [ ] 降级链任一环节失败不阻塞面试流程
