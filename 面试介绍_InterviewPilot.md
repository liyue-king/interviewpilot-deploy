# InterviewPilot 项目面试介绍（自我介绍 + 技术问答全攻略）

> 用途：面试时向面试官系统介绍本项目。覆盖「服务对象 / 技术栈 / 你做的模块 vs AI 写的 / AI 能力对比 / vibe coding 心得与 skill / 前端设计与 Stitch / Redis 与沙箱等延伸技术点」。
> 阅读建议：带 ⭐ 的是高频追问点，建议优先背熟；带「诚实」标记的地方是容易被深挖、必须如实回答的点。

---

## 〇、一句话电梯陈述（开场用）

> InterviewPilot 是一个 **AI 数字面试官平台**：用户选择岗位/难度/面试官风格后，与 AI 进行多轮模拟面试，AI 实时评分、追问、生成带雷达图的复盘报告，并支持会员付费与 AI 助手答疑。我负责后端核心业务（面试状态机、AI 评分引擎、追问机制、JWT 认证）以及用 Stitch 重做的前端设计，整个项目以 vibe coding 方式完成，过程中对比使用了 Claude Code / Trae / CodeBuddy 等 AI 工具。

---

## 一、这个项目服务对象是谁？（用户 / 市场定位）

**目标用户（PRD 明确）**
| 用户群体 | 痛点 | 平台提供的价值 |
| --- | --- | --- |
| 应届毕业生 | 缺乏面试经验、不知道怎么答 | 随时开练、即时评分与薄弱点 |
| 转行开发者 | 需要快速适应技术面试套路 | 按岗位定制题库与追问 |
| 资深工程师 | 想保持状态、冲击大厂 | 高难度题目 + 多人设面试官 |

**核心价值主张**：个性化（按水平定制）、即时反馈（实时评分）、高效便捷（随时模拟）。
**商业模式**：免费体验 + 支付宝会员付费（代码里已有订单/支付/会员字段 `is_member`）。
**差异化**：相比 Pramp / Interviewing.io（真人对练、需预约、贵）、牛客/LeetCode（偏笔试、UI 老），强调「AI 驱动的即时客观评分 + 现代 UI/UX + 一站式（面试+报告+未来笔试+简历分析）」。

> ⭐ 面试官可能追问：「你怎么验证这个需求的真实性？」→ 诚实回答：这是个人练手项目，需求来自我对求职市场的观察 + 竞品分析（文档里有竞品对比表），没有做真实用户调研。

---

## 二、该项目使用的技术有哪些？（技术栈全景）

### 后端
| 技术 | 用途 | 关键文件 |
| --- | --- | --- |
| **FastAPI** | 异步 Web 框架，自动 Swagger 文档 | `backend/main.py` |
| **SQLAlchemy 2.0** | ORM（模型/会话/查询） | `backend/app/models/*` |
| **Pydantic / pydantic-settings** | 请求/响应校验、配置管理 | `backend/app/schemas/*`、`core/config.py` |
| **Uvicorn (ASGI)** | 生产服务器 | `main.py` |
| **MySQL 8.0** | 关系数据库（用户/订单/面试数据） | docker-compose |
| **Redis 7** | 缓存（订单/验证码/参考答案） | `core/redis.py` |
| **python-jose + bcrypt** | JWT 签发校验 / 密码加盐哈希 | `core/security.py` |
| **httpx（异步）** | 调用外部 AI/支付服务 | `services/dify.py`、`deepseek.py`、`payment.py` |
| **Dify** | AI 工作流（出题 + 评分 + 助手对话） | `services/dify.py` |
| **DeepSeek** | 评分兜底 LLM | `services/deepseek.py` |
| **科大讯飞（iflytek）** | 语音识别 STT + 语音合成 TTS | `services/iflytek.py`（WebSocket + ffmpeg） |
| **支付宝开放平台 SDK** | 会员支付 | `services/payment.py` |
| **Docker / docker-compose** | 容器化部署编排 | `docker-compose.yml` |

### 前端
| 技术 | 用途 | 关键文件 |
| --- | --- | --- |
| **Vue 3**（`<script setup>` 组合式 API） | 框架 | `frontend-new/src` |
| **Vite 8** | 构建工具 | `vite.config.js` |
| **Pinia 3** | 状态管理（用户/面试） | `src/stores/*` |
| **Vue Router 4** | 路由 + 路由守卫 | `src/router/*` |
| **Axios** | HTTP 客户端（拦截器封装） | `src/api/*` |
| **Element Plus 2** | UI 组件库 | 全局引入 |
| **ECharts 6** | 雷达图/趋势图/词云 | `ReportView/DashboardView` |
| **Stitch（Google）→ 设计稿** | 产出了 Neo-Professional 暗色设计系统 | `docs/04_前端设计方案.md` 落地于 `frontend-new` |

### 架构分层（后端）
```
api/       路由层（接收请求、调 service、返回 ApiResponse）
services/  业务逻辑层（面试状态机、评分、支付、AI 封装）
models/    ORM 模型层（users / interview_* / orders）
schemas/   数据校验层（Pydantic）
core/      基础设施（config / database / redis / security / dependencies / email）
```
> ⭐ 必会答：「为什么分层？」→ 职责分离、可测试、业务逻辑与 HTTP 解耦、便于 AI 分模块生成与维护。

---

## 三、你完成的是哪些模块？哪些让 AI 写的？你对 AI 写的东西都了解吗？

### 3.1 我的「手写 + 吃透」核心模块（面试必问，能逐行讲）
这部分是我亲自设计、亲自联调、能讲清每一行的：

1. **JWT 登录注册完整流程**（认证体系）
   - `core/security.py`：`bcrypt.gensalt()` 加盐哈希 + `jwt.encode/decode`（HS256，payload 含 `sub/exp/iat`，7 天过期）。
   - `core/dependencies.py`：`get_current_user` 依赖注入，从 `Authorization: Bearer` 解 token → 查库 → 返回 `User`；`get_current_admin` 做管理员鉴权。
2. **SQLAlchemy 模型与关系**（面试/订单数据建模）
   - `users`、`interview_sessions`（一对多 `interview_rounds`）、`follow_up_records`、`interview_questions`、`interviewer_profiles`、`orders`。
   - 关键设计：用 JSON 字段 `report_json` 冗余存整份报告（避免连表查询、结构可变）；追问通过 `is_follow_up` + `follow_up_level` 控制。
3. **面试核心业务逻辑 / 状态机**（`services/interview.py`，最核心）
   - `start_interview`：建 session、按岗位+难度取首题、建首轮 round。
   - `submit_answer`：保存答案 → **先 commit 释放行锁**（避免 Dify 长调用阻塞后续请求，这是联调时踩的坑）→ 调 AI 评分 → 判断追问或下一题 → 第 10 轮自动生成报告。
   - **追问机制**：Dify 返回 `next_action==0` 需追问，最多 2 次（`follow_up_level<2`）。
   - **降级评分**：Dify 不可用 → 回退 DeepSeek → 再失败 → 默认 70 分兜底。
   - 报告聚合：四大维度（技术/完整性/表达/实战）平均分 + 同岗位基准线 + 薄弱点去重。
4. **Redis 缓存用法**（`services/order.py`、`report.py`）：订单缓存 `order:{no}` TTL 300s、参考答案 `answer:{id}` TTL 3600s、验证码 `sms:{email}` TTL 300s，含「缓存未命中→查库→重新缓存」与超时关单逻辑。
5. **AI 服务封装边界**：`dify.py` 的 `run_workflow` / `score_answer`（解析 `next_action`、1-5 分制归一化到 0-100、去 `<think>` 标签）、`deepseek.py` 的 `_chat` 异步封装、`iflytek.py` 的 WebSocket 鉴权（HMAC-SHA256）与 ffmpeg 转码。
6. **联调与修 Bug**（真实证据在 `.trae/documents/bugfix-plan.md` 与 `需要修的bug.md`）
   - Bug1：`len(user_answer)` 因字段名不一致拿到 `None` 导致 500（前端发 `answer`、后端取 `user_answer`）。
   - Bug2：TTS 字段名不匹配（`audio_url` vs `audio`）。
   - Bug3：题目不显示（前端读 `current_question`、后端返回 `current_round`）。
   - 还有注册 422、资料编辑、头像/用户名修改、报告假数据等。

### 3.2 让 AI 辅助生成、我负责「验收与联调」的部分
| 模块 | AI 参与度 | 我的把关动作 |
| --- | --- | --- |
| 前端页面 UI（Element Plus 组装） | 高（70%） | 用 Stitch 设计系统统一风格、联调字段、修 bug |
| Dockerfile / docker-compose | 高（80%） | 理解每条指令、确认服务依赖与健康检查 |
| 路由/Store/拦截器模板 | 中（50%） | 按项目约定改写（token 字段名、401 跳转） |
| 统计/历史/报告接口的 CRUD | 中（50%） | 核对分页、聚合 SQL、响应结构 |
| 文档（docs/、开发文档/） | 高 | 作为「需求与验收标准」，用来对齐我与 AI 的认知 |

### 3.3 ⭐ 诚实回答：「你对 AI 写的东西都了解吗？」
> **分两层答（这是最稳妥、最显专业的说法）：**
- **核心链路（认证、ORM、面试状态机、评分降级、Redis）—— 100% 了解**，因为我手写并逐行联调过，bug 也是我定位修的。
- **UI 与配置类（页面、Docker、部分 CRUD）—— 了解「结构与原理」，但不一定逐行敲过**。我的做法是：AI 生成后我会**读代码 + 跑联调 + 用测试覆盖边界**，确保「能讲清楚、能改、出问题能定位」。我刻意把「AI 生成」和「我负责」分开管理（见 3.2 表），这样面试时每一句都能落地。
- 我不会说「全是 AI 写的我也不懂」——那是减分项；也不会说「每一行都手写」——那是谎言，面试官一追问就露馅。

---

## 四、vibe coding 中你对比过这些 AI 的能力吗？哪个最好用？

> 项目里留下了多工具痕迹：`.claude/`（Claude Code）、`.trae/`（Trae，且 `bugfix-plan.md` 质量很高）、`.idea/`（JetBrains IDEA）+ 当前 CodeBuddy/WorkBuddy。说明我确实多工具并行对比过。

### 4.1 对比（基于真实使用体验）
| 工具 | 优势 | 劣势 | 我在本项目里的用法 |
| --- | --- | --- | --- |
| **Claude Code** | 长上下文、读全仓库级理解强、一次产出结构清晰的大块代码；适合「从 0 搭骨架」 | 贵、上下文易溢出、需要会写 `CLAUDE.md` 约束 | 生成后端分层骨架、长文档（docs/ 风格接近） |
| **Trae** | 国内访问快、中文友好、**内置结构化任务/bug 修复计划能力**（证据：`.trae/documents/bugfix-plan.md` 把 8 个 bug 根因分析得很清楚） | 复杂架构偶有误判 | 联调、修 bug、生成修复计划 |
| **CodeBuddy / WorkBuddy** | 与 IDE 深度集成、文件/命令/可视化一体、中文好、有 skill 机制 | 重度任务偶尔需要人工收口 | 日常开发、读代码、出本文档这类「交付物」 |
| **IDEA + Copilot** | 补全快、重构稳 | 架构级生成弱、不懂我整个项目约定 | 小范围改代码、重命名、补类型 |

### 4.2 哪个最好用？（给一个不偏不倚、有主见的结论）
> **没有「唯一最好」，关键是「分工」**：
- **搭架构 / 写核心模块** → 用 Claude Code 或 CodeBuddy 这类「能读全仓库的 agent」，因为它们不会写出和系统约定冲突的代码。
- **联调改 bug** → Trae 的「计划+执行」模式体验最好（先给根因分析再改，可控）。
- **日常补全** → IDEA Copilot 最快。
- **最终结论**：本项目产出质量最高的一段是「先用 Claude/CodeBuddy 出骨架与文档 → 再用 Trae 做联调修复 → 我本人做验收」。**比单押一个工具强**。真正「最好用」的是「规范先行 + 多工具分工 + 我守住核心」这套方法论。

---

## 五、你如何使用 vibe coding 编码？讲讲心得，你的 skill 有哪些？前端怎么设计的（Stitch）？

### 5.1 我的 vibe coding 工作流（5 步闭环）
1. **规范先行（Plan）**：先写需求/设计文档（`开发文档/` 的 7 天手写计划、`docs/04` 前端方案），把「必须手写」和「可 AI 辅助」的边界划清（见任务分配文档的表格）。
2. **骨架交给 AI、核心自己写**：让 AI 生成目录结构与模板，但 JWT/ORM/状态机这类面试必问模块我亲自写。
3. **小步快跑 + 立即联调**：每加一个接口就 Postman/前端联调，字段名不一致马上暴露（Bug1/2/3 都是这么抓出来的）。
4. **降级与容错是第一公民**：AI 服务不可用时必须兜底（Dify→DeepSeek→默认分），这是生产级思维。
5. **文档即验收标准**：docs/ 既是给 AI 的 prompt，也是我自己面试复习的 checklist。

### 5.2 vibe coding 心得（⭐ 可原话输出）
- **「AI 写、我负责」**：永远清楚哪行代码我自己能解释。把 AI 当「高级实习生」，review 比生成重要。
- **「先对齐再生成」**：给 AI 一份设计文档，比反复口头描述强 10 倍；上下文越准，产出越可用。
- **「字段契约」是前后端联调的最大雷区**：本项目 8 个 bug 里一大半是前端发的字段名和后端取的不一致。**先定 API 契约（schema），再各自实现**，能消灭 90% 联调问题。
- **「先 commit 释放锁」这类细节，AI 一开始不会帮你考虑**，需要你懂数据库并发才加得进去——这就是「了解 AI 写的东西」的意义。
- **「宁可降级，不要雪崩」**：任何外部依赖（AI/支付/语音）都要有兜底，否则一个第三方抖动全站 500。

### 5.3 我使用的「skill」（两层含义，都答上更完整）
**A. 工作流层面的可复用 pattern（本项目沉淀的）：**
- 规划文档 skill：7 天手写计划 + 前端设计系统文档，作为 AI 的「系统提示」。
- Bugfix-plan skill：像 Trae 那样「先根因分析、再改、再给验证计划」的修复套路（见 `.trae/documents`）。
- 降级容错 skill：外部服务调用三档兜底。
- 字段契约 skill：先定 schema 再联调。

**B. 工具（WorkBuddy/CodeBuddy）层面的 skill 机制：**
- 当前环境有 `skill-creator` / `find-skills` 等机制，可把「读代码→出交付物」「修联调 bug」这类流程固化成可复用 skill。
- 我的体会：**把一次成功的 multi-step 流程沉淀成 skill，比每次重新 prompt 更稳**，这也是我帮你产出这篇文档时会考虑固化的点。

### 5.4 前端设计（Stitch 怎么用的）⭐
- **原版（`frontend/`）**：暖色调纸张风格（Warm Paper，米黄 `#F5F0E8` + 松绿），组件高度依赖 Element Plus，存在「视觉疲劳、品牌模糊、动效平淡、可视化弱」问题（见 `docs/04` 第一部分）。
- **重设计版（`frontend-new/`，包名 `interviewpilot-new`）**：用 **Google Stitch** 产出设计稿，落地为 **「Neo-Professional」暗色设计系统**：
  - 背景层次 `--bg-deep #0F1419` / `--bg-surface #1A1F26` / `--bg-elevated #242B35`；
  - 主色科技蓝紫 `--primary #6366F1`，渐变 `--gradient-primary: linear-gradient(135deg,#6366F1,#8B5CF6)`；
  - 文字/边框/阴影用 CSS 变量统一管理；玻璃态卡片 `backdrop-filter: blur`；按钮/卡片 hover 发光上移。
- **页面**：首页（Hero 光晕 + 功能卡片）、配置页（`ConfigView`）、面试间（`StageView` —— 数字人头像呼吸/旋转光晕、麦克风波纹、状态点 listening/speaking/thinking）、报告页（评分圆环 SVG + 雷达图 + 薄弱点卡片）、仪表盘（趋势图/雷达/词云）。
- **Stitch 的定位**：它是「设计 → 代码」的桥梁，我**用 Stitch 定视觉语言与组件规范**，再交给 AI 按这套 CSS 变量体系生成 Vue 组件，保证全家风格统一。证据：`frontend-new/src/style.css`、`App.vue` 及各 View 都引用了 `--bg-deep`/`#6366F1` 这套变量。

---

## 六、延伸技术点（面试官可能深挖的「你这个项目里用了 X，你了解多少？」）

### 6.1 Redis —— 了解度（⭐ 高频）
**我在项目里怎么用的**：连接池（`max_connections=10`，`get_redis` 用 `yield` 归还而非关闭）、三类缓存（订单 300s / 参考答案 3600s / 验证码 300s）、缓存未命中回源 MySQL、订单超时关单（Redis key 过期即视为放弃支付）。

**面试官可能追问 + 我的回答要点**：
- **Redis 为什么快？** 内存存储（O(1)）、单线程避免锁竞争、IO 多路复用（epoll）、高效数据结构（SDS/跳表/ziplist）。
- **缓存三大问题**：缓存穿透（查不存在的 key→布隆过滤器/空值缓存）、缓存击穿（热点 key 失效→互斥锁/逻辑过期）、缓存雪崩（大量 key 同时过期→ TTL 加随机值）。本项目用「查库回填 + 合理 TTL」规避。
- **怎么实现分布式锁？** `SET lock NX EX` + 唯一 value，释放用 Lua 脚本保证原子性（防误删别人的锁）。
- **持久化**：RDB（快照，快但可能丢数据）/ AOF（追加命令，更可靠）。本项目 Redis 只做缓存，丢了我们能从 MySQL 重建，所以不用强持久化。

### 6.2 沙箱（Sandbox）—— 了解度（⭐ 诚实重点）
> **重要诚实说明**：当前代码里出现的 "sandbox" 只有两类——① 支付宝**沙箱环境**（`ALIPAY_GATEWAY_URL=...sandbox.dl.alipaydev.com`，用于支付联调）；② 一个 `/sandbox-user` 测试接口。**真正的「代码执行沙箱」是 PRD 里 P2 阶段的「模拟笔试系统」规划（在线编码 + 自动判题），尚未在代码中实现。** 但我理解它的设计：

**沙箱是什么**：执行用户上传的不可信代码（Python/JS/Java/Go）的运行环境，必须隔离，防止越权、挖矿、删库。

**我会怎么实现（设计能力）**：
- **容器隔离**：每个提交起一个临时 Docker 容器，`--network none` 断网、`--memory`/`--cpus` 限制资源、`--pids-limit` 限制进程数、只读根文件系统 + 临时 tmpfs 写区。
- **更轻量**：`nsjail` / `gVisor`(runsc) / `Firecracker` 微虚机，比裸 Docker 更安全。
- **系统调用过滤**：`seccomp` 黑名单禁掉 `fork`/`execve` 等危险调用。
- **超时强杀**：代码运行设硬超时（如 5s），超时直接 kill 容器。
- **判题**：捕获 stdout + 退出码，与测试用例比对；资源超限（OOM/超时）判为 RE/TLE。
- 前端用 **Monaco Editor**（VS Code 同款）做编辑器。

> 这样答既诚实（没实现）又展示（懂原理、能设计），比硬说「我做了」稳得多。

### 6.3 其他高频延伸点（速答清单）
- **为什么用 FastAPI？** ASGI 异步、基于 Starlette+Pydantic、自动 Swagger、类型提示即文档。
- **异步 async/await 原理？** 协程在 `await` 处让出控制权，事件循环调度，不阻塞线程；适合 IO 密集（调 AI/DB）。
- **JWT 为什么无状态？** 服务端不存 session，token 自带签名防篡改；缺点是退出登录需前端清 token 或加黑名单。
- **bcrypt 为何优于 MD5？** 自带盐值 + 自适应成本因子，抗彩虹表与暴力破解；MD5 已碰撞可被秒破。
- **支付安全**：支付宝异步回调 `notify` 必须**验签**（`alipay.verify`）后再改库，且订单状态变更要幂等（防止重复回调）。本项目 `payment.py` 做了验签 + `TRADE_SUCCESS` 幂等。
- **语音链路**：讯飞用 **WebSocket + HMAC-SHA256 鉴权**，STT 把音频切片（1280B/40ms）流式推；TTS 收 PCM 后用 `pcm_to_wav` 包装；WAV→PCM 用 ffmpeg 转 16kHz/16bit/mono。

---

## 七、可能被追问的「灵魂问题」与回答模板

| 追问 | 推荐回答 |
| --- | --- |
| 「这项目是不是基本 AI 写的？」 | 「核心链路（认证/ORM/面试状态机/评分降级/Redis）是我手写联调的；UI 与配置类由 AI 生成，我负责验收。每一行代码我都能解释。」 |
| 「AI 生成的你真看懂了吗？」 | 见第三章 3.3（分层诚实回答）。 |
| 「你遇到最难的一个 bug 是？」 | 「面试提交 500：`len(user_answer)` 拿到 None。根因是前端发 `answer`、后端取 `user_answer` 字段名不一致。教训是先把 API 契约（schema）定死再联调。」 |
| 「沙箱你真做过吗？」 | 见 6.2（诚实：支付宝沙箱用了，代码执行沙箱是规划中，但我能讲设计）。 |
| 「如果 AI 服务全挂了怎么办？」 | Dify→DeepSeek→默认 70 分兜底；语音不可用降级为文字；支付回调失败可重试+对账。 |
| 「并发下会出什么问题？」 | 已用「先 commit 释放行锁」避免长 AI 调用阻塞；订单用 Redis 锁/幂等防超卖。 |

---

## 八、一句话收尾（结束陈述）

> 「这个项目让我把 FastAPI 分层、JWT、SQLAlchemy、Redis 缓存、异步 AI 调用、降级容错、支付验签、WebSocket 语音这些知识点串成了一条真实可用的链路；同时我也沉淀了一套 vibe coding 方法论——规范先行、核心手写、AI 辅助、我负责验收。接下来可以聊任意模块的细节。」

---

*附：本项目关键代码索引*
- 认证：`backend/app/core/security.py`、`backend/app/core/dependencies.py`
- 面试状态机/评分：`backend/app/services/interview.py`、`backend/app/api/interview.py`
- AI 封装：`backend/app/services/dify.py`、`deepseek.py`、`iflytek.py`
- 缓存：`backend/app/core/redis.py`、`services/order.py`
- 支付：`backend/app/services/payment.py`、`api/payment.py`
- 前端（Stitch 暗色版）：`frontend-new/src`（StageView=面试间，ReportView=报告，style.css=设计变量）
- 联调证据：`需要修的bug.md`、`.trae/documents/bugfix-plan.md`
