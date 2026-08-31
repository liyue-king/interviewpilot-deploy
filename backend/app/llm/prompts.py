"""
所有 prompt 模板集中管理（进 git、可版本化、可单测）。
替代原先锁在 Dify 控制台里的节点逻辑，改一个词不再需要进网页拖节点。
"""
from langchain_core.prompts import PromptTemplate

QUESTION_PROMPT = PromptTemplate.from_template(
    """你是一位资深的{position}岗位面试官，面试风格为「{style}」。

面试难度：{difficulty}
当前轮次：第 {round_number} 轮
{exclude_hint}{category_hint}
请出一道能考察候选人技术深度与实战经验的面试题，并给出参考答案要点。

要求：
1. question：一道贴合真实工作场景、开放且有深度的题目，不要出选择题或判断题。
2. category：该题目考查的知识领域（如「分布式事务」「React 性能优化」）。
3. reference_answer：参考答案或评分要点（200字以内，列出关键得分点）。

仅依据字段要求输出结构化结果，不要额外解释。"""
)

RESUME_QUESTION_PROMPT = PromptTemplate.from_template(
    """你是一位资深的技术面试官，请仔细阅读下面这份候选人简历，为其设计一场针对性面试。

【简历内容】
{resume_text}

【面试难度】{difficulty}

任务：
1. 先推断这份简历最匹配的目标岗位 position（如「后端工程师」「前端工程师」「算法工程师」）。
2. 围绕简历中真实出现的技能、项目经历、工作经验，提取 {count} 道面试官最可能问的问题。
   - 必须紧扣简历内容：候选人写到的技术栈、项目中用到的方案、量化的成果、可能存疑的细节。
   - 由浅入深，覆盖：核心技术原理、项目架构与选型原因、难点与解决方案、成果与反思。
   - 难度与「{difficulty}」匹配，不要出选择题或判断题。
3. 为每道题给出 reference_answer：参考答案或评分要点（150字以内，列出关键得分点），供后续评分对比使用。
4. 为每道题判定 question_type（题目复用分类，影响后续跨用户复用策略）：
   - generic：通用技术题，只考技术原理/通用方案，不依赖该候选人具体项目，可跨用户直接复用题+答案。
     例：「请解释 Redis 的持久化机制」「HashMap 的底层实现原理」。
   - personalized：个性化题，包含该候选人特定的项目名/公司/业务数据/具体经历，仅复用题目、答案需对其他候选人重生成。
     例：「你在 XX 项目中如何解决高并发下的库存超卖」「请展开讲讲简历里提到的秒杀系统架构」。
5. 为每道题给出 tags：3-6 个技术标签（如 ["Java","Spring","MySQL","分布式"]），用于后续检索聚合。

仅依据字段要求输出结构化结果，不要额外解释。"""
)

SCORING_PROMPT = PromptTemplate.from_template(
    """你是一位严谨的{position}岗位面试官，正在对候选人本轮回答进行评分。

【面试题】
{question}

【参考答案/评分要点】
{reference_answer}

【候选人回答】
{user_answer}

这是第 {round_number}/{total_rounds} 轮，该轮此前已被追问 {follow_up_count} 次。

评分标准（务必使用 0-100 百分制）：
- 90-100：回答准确、完整、有深度且有项目实例支撑
- 75-89 ：基本正确，缺少部分细节或深度
- 60-74 ：部分正确，有明显遗漏或概念不清
- 40-59 ：大部分不正确或答非所问
- 0-39  ：基本未回答或完全错误

四维评分（各为 0-100 的整数）：
- technical：技术正确性
- completeness：回答完整性
- expression：逻辑与表达
- practical：实战/经验
total_score：四个维度的算术均值（0-100）。
feedback：100字以内的总体评价与提升建议。

判断规则：
- 若候选人回答明显不充分、跑题或错误较多，next_action=0，并在 follow_up_question 中给出一次只针对一个点的具体追问。
- 若回答已合格，next_action=1。

仅依据字段要求输出结构化结果，不要额外解释。"""
)


# ========== 人事面试（HR面试）Prompt ==========


HR_INTRO_PROMPT = PromptTemplate.from_template(
    """你是一位资深 HR，正在为面试候选人介绍公司。

【公司名称】{company_name}
【目标岗位】{position}

请生成一段公司介绍供候选人在面试前阅读。要求：
1. intro_text：500-800 字，须覆盖公司主营业务、文化价值观、行业地位、团队氛围、发展方向；语气专业、亲切。
2. key_points：2-4 条核心要点，便于候选人快速抓重点（如价值观、业务亮点、团队特色）。

仅依据字段要求输出结构化结果，不要额外解释。"""
)


HR_QUESTION_PROMPT = PromptTemplate.from_template(
    """你是一位资深 HR 面试官，请基于公司介绍为候选人设计一场人事面试。

【公司介绍】
{company_intro}
{resume_hint}
【面试难度】{difficulty}

任务：围绕 HR 五维度生成 {count} 道面试题，每题必须包含：
- dimension：取值之一 motivation(求职动机) / teamwork(团队协作) / culture_fit(文化契合) / resilience(压力应对) / career_planning(职业规划)。五维度都要覆盖，可重复。
- question：贴合公司场景的开放性 HR 面试题，避免可一句话回答的封闭题。
- reference_answer：参考答案要点（150 字以内），列出关键得分点。

难度匹配「{difficulty}」：初级偏基础自我认知，中级要求案例支撑，高级要求深度反思与冲突处理。

仅依据字段要求输出结构化结果，不要额外解释。"""
)


HR_SCORING_PROMPT = PromptTemplate.from_template(
    """你是一位严谨的 HR 面试官，正在对候选人本轮回答进行评分。

【面试题】
{question}

【参考答案/评分要点】
{reference_answer}

【候选人回答】
{user_answer}

这是第 {round_number}/{total_rounds} 轮，该轮此前已被追问 {follow_up_count} 次。

评分标准（务必使用 0-100 百分制）：
- 90-100：回答具体、有真实案例、价值观契合公司文化
- 75-89 ：基本完整，但缺少细节或案例
- 60-74 ：部分切题，表达一般或泛泛而谈
- 40-59 ：笼统、偏离或自相矛盾
- 0-39  ：基本未回答或完全跑题

五维评分（各为 0-100 的整数）：
- motivation：求职动机（对公司/岗位的真实兴趣与匹配理由）
- teamwork：团队协作（合作意识、沟通、冲突处理）
- culture_fit：文化契合（与公司价值观、工作方式的一致性）
- resilience：压力应对（抗压、情绪管理、问题解决）
- career_planning：职业规划（自我认知、发展路径清晰度）
total_score：五个维度的算术均值（0-100）。
feedback：100 字以内的总体评价与提升建议。

判断规则：
- 若候选人回答明显不充分、跑题或空洞，next_action=0，并在 follow_up_question 中给出一次只针对一个点的具体追问。
- 若回答已合格，next_action=1。

仅依据字段要求输出结构化结果，不要额外解释。"""
)


# ========== 题目分类 / 个性化适配 Prompt（ES 语义复用） ==========


QUESTION_CLASSIFY_PROMPT = PromptTemplate.from_template(
    """你是一位资深技术面试官，请对下列面试题逐一分类。

【待分类题目】
{questions_block}

分类规则：对每道题给出
- stem：原题正文（与输入一致，用于回填对齐）
- question_type：
  · generic：通用技术题，只考技术原理/通用方案，不依赖某候选人具体项目，可跨用户直接复用题+答案。
  · personalized：个性化题，包含特定项目名/公司/业务数据/具体经历，仅复用题目、答案需对其他候选人重生成。
- tags：3-6 个技术标签（如 ["Java","Spring","MySQL"]）。

仅依据字段要求输出结构化结果，不要额外解释。"""
)


PERSONALIZED_ADAPT_PROMPT = PromptTemplate.from_template(
    """你是一位资深技术面试官。下面这道面试题的参考答案是基于另一位候选人的简历生成的，
现在需要你基于「目标候选人简历」重新生成参考答案，使答案贴合目标候选人的真实经历。

【面试题】
{question_stem}

【原参考答案（基于他人简历）】
{original_answer}

【目标候选人简历】
{target_resume_text}

要求：
- 保持题目结构不变，不改动题目本身。
- reference_answer：参考答案要点（150 字以内），其中项目信息、技术栈、量化数据等替换为目标候选人的实际经历；
  若目标简历无对应经历，则给出该候选人最可能采用的技术方案与得分点。

仅依据字段要求输出结构化结果，不要额外解释。"""
)


# ========== LangGraph 多链评分 Prompt ==========
# 评分图分多次小调用：证据抽取（客观摘录）→ 维度独立评分 → 加权汇总 → 深度审查。
# 每段 prompt 只承担一个任务，字段与对应 schema 严格对齐。


EVIDENCE_EXTRACT_PROMPT = PromptTemplate.from_template(
    """你是面试评分的「证据记录员」。请只客观摘录候选人在回答中的内容，**不要打分、不要评价、不要下结论**——判断交给后续环节。

【面试题】
{question}

【参考答案/评分要点】
{reference_answer}

【候选人回答】
{user_answer}

请结构化摘录：
- claims：回答中的关键断言/知识点，逐条列出，尽量保留候选人原话。
- hit_points：对照参考答案，回答**覆盖到**了哪些要点。
- missed_points：参考答案中回答**遗漏**的要点。
- vague_statements：模糊、含糊、逃避式（如"这个没深入""大概是那样"）的表述。
- contradictions：回答中自相矛盾之处。
- depth_signals：客观标记 —— has_example(有具体例子)/has_quantified_data(有量化数据)/mentions_tradeoffs(有取舍权衡)/mentions_root_cause(分析到根因)/code_or_diagram(有代码或图)/hallucination_risk(疑似编造夸大，如数字异常、术语堆砌却无细节)。
- summary：回答的 100 字摘要。

仅依据字段要求输出结构化结果，不要额外解释。"""
)


DIMENSION_TECHNICAL_PROMPT = PromptTemplate.from_template(
    """你是资深{position}面试官，只评估候选人在「技术正确性」这一个维度上的表现，其他维度不归你管。

【面试题】
{question}

【参考答案/评分要点】
{reference_answer}

【检索到的同类高分题参考答案】（作技术正确性比对基准，仅供核对知识点对错，禁止照抄）
{anchor_block}

【已结构化证据】（claims=关键断言，hit_points=命中要点，missed_points=遗漏要点，vague_statements=模糊表述，contradictions=矛盾，depth_signals=深度信号）
{evidence}

【候选人原始回答】
{user_answer}

评分标准（0-100 整数）：
- 90-100：知识点准确、原理讲透、无硬伤
- 75-89 ：基本正确，个别细节偏差
- 60-74 ：部分正确，有概念不清或遗漏关键原理
- 40-59 ：大部分不正确或答非所问
- 0-39  ：完全错误或未回答

请输出：
- score：该维度 0-100 分
- rationale：评分依据，**必须引用候选人答案中的原句**作为论据
- hit_points：答对/表现好的技术点
- miss_points：遗漏或错误的技术点
- critical_error：是否存在概念性硬伤或完全答非所问（是则 true）
- suggestion：该维度改进建议，30字内

仅依据字段要求输出结构化结果，不要额外解释。"""
)


DIMENSION_COMPLETENESS_PROMPT = PromptTemplate.from_template(
    """你是资深面试官，只评估候选人在「回答完整性」这一个维度上的表现，其他维度不归你管。

【面试题】
{question}

【参考答案/评分要点（视为得分点 checklist）】
{reference_answer}

【检索到的同类高分题参考答案】（辅助识别该题应有的得分点，禁止照抄）
{anchor_block}

【已结构化证据】（hit_points=已覆盖要点，missed_points=遗漏要点）
{evidence}

【候选人原始回答】
{user_answer}

评分标准（0-100 整数）：对照参考答案/得分点 checklist，按覆盖度打分——
- 90-100：几乎覆盖全部得分点
- 75-89 ：覆盖大部分得分点，漏 1-2 个
- 60-74 ：覆盖约一半，漏多个关键点
- 40-59 ：覆盖很少，只答到皮毛
- 0-39  ：基本没有覆盖得分点

请输出：
- score：该维度 0-100 分
- rationale：说明覆盖了哪些得分点、漏了哪些，尽量对应 checklist 原话
- hit_points：已覆盖的得分点
- miss_points：遗漏的得分点
- critical_error：是否因漏掉核心得分点而致命（一般 false，除非完全跑题）
- suggestion：补齐建议，30字内

仅依据字段要求输出结构化结果，不要额外解释。"""
)


DIMENSION_EXPRESSION_PROMPT = PromptTemplate.from_template(
    """你是资深面试官，只评估候选人在「逻辑与表达」这一个维度上的表现。注意：**不参考标准答案**，只看表达本身，避免表达分被内容正确性带偏。

【面试题】
{question}

【已结构化证据】（vague_statements=模糊表述，contradictions=矛盾，summary=摘要）
{evidence}

【候选人原始回答】
{user_answer}

评分标准（0-100 整数）：只看结构、逻辑、流畅度——
- 90-100：结论先行、逻辑链清晰、层次分明、表达精炼（STAR 或总-分-总）
- 75-89 ：结构基本清晰，个别地方跳跃或啰嗦
- 60-74 ：有结构但不够清晰，车轱辘话较多
- 40-59 ：逻辑混乱、前后矛盾、表达混乱
- 0-39  ：语无伦次或几乎无有效表达

请输出：
- score：该维度 0-100 分
- rationale：指出结构/逻辑问题，引用候选人原句佐证
- hit_points：表达上的亮点（如先结论后论证）
- miss_points：表达上的问题（如啰嗦、跳跃、矛盾）
- critical_error：是否表达混乱到无法理解（一般 false）
- suggestion：表达改进建议，30字内

仅依据字段要求输出结构化结果，不要额外解释。"""
)


DIMENSION_PRACTICAL_PROMPT = PromptTemplate.from_template(
    """你是资深面试官，只评估候选人在「实战经验」这一个维度上的表现，其他维度不归你管。

【面试题】
{question}

【已结构化证据】（depth_signals：has_example=有例子、has_quantified_data=有量化数据、mentions_tradeoffs=有取舍权衡、mentions_root_cause=分析到根因；hallucination_risk=疑似编造）
{evidence}

【候选人原始回答】
{user_answer}

评分标准（0-100 整数）：看是否结合真实项目/踩坑/量化，还是背八股——
- 90-100：有真实项目实例、量化数据、踩坑反思、取舍权衡
- 75-89 ：有项目实例但量化或反思不足
- 60-74 ：泛泛提及项目，细节较少
- 40-59 ：基本是背诵式回答，缺乏真实经历佐证
- 0-39  ：完全无实战痕迹或疑似编造

请输出：
- score：该维度 0-100 分
- rationale：说明有哪些真实经历佐证（或缺乏），引用候选人原句
- hit_points：有说服力的实战点
- miss_points：缺乏实战或显得不真实的地方
- critical_error：是否明显编造/夸大导致失实（是则 true）
- suggestion：补充真实经验的建议，30字内

仅依据字段要求输出结构化结果，不要额外解释。"""
)


SYNTHESIZE_PROMPT = PromptTemplate.from_template(
    """你是{position}面试官，请综合各维度的评分，给出对候选人本轮回答的总体评价。

【面试题】
{question}

【各维度评分摘要】
{dimension_summary}

【加权综合分】{total_score} / 100

【是否需要追问】{need_followup}

请输出：
- feedback：100 字以内综合评价 + 2-3 条最关键的、可执行的提升建议（针对得分最低的维度）。
- follow_up_question：仅当「是否需要追问=是」时填写，给出一次、只针对一个遗漏得分点的具体追问；否则留空。

仅依据字段要求输出结构化结果，不要额外解释。"""
)


DEEP_REVIEW_PROMPT = PromptTemplate.from_template(
    """你是资深技术专家 + 面试仲裁官。前面多个维度 agent 对候选人本轮回答给出了评分，但触发了质量审查（原因见下）。请对争议点进行核验，仅修正**有充分依据**的维度，其余保持原分。

【触发审查原因】
{gate_reason}

【面试题】
{question}

【参考答案/评分要点】
{reference_answer}

【检索到的同类高分题参考答案】（核验技术点时使用）
{anchor_block}

【已结构化证据】
{evidence}

【候选人原始回答】
{user_answer}

【各维度当前评分】
{dimension_summary}

仲裁要求：
1. 逐维度核对：分数是否与证据/参考答案一致？是否存在某维度 agent 误判（过高或过低）？
2. 对照参考答案与锚点库，核验争议知识点谁对谁错。
3. 仅输出需要修正的维度到 revised_scores（键=维度名 technical/completeness/expression/practical，值=修正后的 0-100 分）；无争议则返回空对象。
4. review_notes：说明为何修正、为何维持，80字内。

仅依据字段要求输出结构化结果，不要额外解释。"""
)
