# Bug 修复计划 — 需要修的bug.md

## 概述

修复 8 个 bug，涉及前端（frontend-new）和后端（backend）的联调问题。

---

## Bug 清单与根因分析

### Bug 1: 面试回答 500 错误（TypeError: NoneType has no len()）

**根因**: 前后端字段名不一致。
- 前端 `StageView.vue` 第 191 行发送: `{ interview_id, answer, question_index }`
- 后端 `interview.py` 第 56 行读取: `data.get("user_answer")` → 得到 None
- 后端 `services/interview.py` 第 294 行: `len(user_answer)` → `len(None)` → 500

### Bug 2: 面试界面没有语音（TTS 不播放）

**根因**: 前后端返回字段不匹配。
- 后端 `synthesize` 接口返回: `{ audio: "<base64>", format: "wav" }`
- 前端 `StageView.vue` 第 93 行读取: `res.data.audio_url` 或 `res.data.url` → 不存在 → 不播放

### Bug 3: 面试界面题目不显示

**根因**: 前后端字段名不一致。
- 后端 `/interview/status/{id}` 返回: `data.current_round: { round, question_id, stem, category }`
- 前端 `StageView.vue` 第 286 行读取: `data.current_question` 或 `data.question` → 不存在 → 题目不显示

### Bug 4 & 5 & 6: 用户资料编辑 / 头像更换 / 用户名修改

**根因**: 功能完全缺失。
- 后端: 只有 `PUT /user/password` 接口，无 profile 更新 / 头像上传接口
- 前端: DashboardView 的"编辑资料"和"修改密码"按钮只弹"即将上线"提示
- User 模型有 `avatar` 字段（String 255, nullable）但未使用
- api/index.js 无 `updateProfile` / `uploadAvatar` 函数

### Bug 7: 面试报告能力多维度分析数据不完整

**根因**: 后端报告数据结构不完整。
- 后端 `_generate_report` 返回 `radar_data` 但:
  - `avg_scores` 硬编码为 `[72, 68, 70, 65]`（第 483 行）
  - 实时生成时 `avg_scores` 为空数组 `[]`（第 124 行）
  - 无 `abilities` 字段（前端期望 `data.abilities` 做维度卡片）
  - `summary` 硬编码为"面试报告"或"整体表现良好..."
- 前端 ReportView 逻辑正确，但后端数据缺失导致维度卡片 description 为空、雷达图无平均分对比线

### Bug 8: 注册 422 Unprocessable Content

**根因**: 前端发送字段与后端 Schema 不匹配。
- 后端 `RegisterSchema` 要求 5 个字段: `username, email, password, confirm_password, verify_code`
- 前端 `RegisterView.vue` 只发送 4 个: `username, email, password, verifyCode`
  - 缺少 `confirm_password` 字段
  - `verifyCode` 应为 `verify_code`（snake_case）

---

## 修复方案

### 修复 1: 面试回答字段名对齐（Bug 1）

**文件**: `frontend-new/src/views/StageView.vue`

将 `doSubmit` 函数中提交回答的字段名改为与后端一致:
- `answer` → `user_answer`
- `question_index` → `question_stem`（传当前题目文本）

同时后端 `services/interview.py` 第 294 行加防御: `user_answer = user_answer or ""`

### 修复 2: TTS 语音播放（Bug 2）

**文件**: `frontend-new/src/views/StageView.vue`

修改 `playTTS` 函数，处理后端返回的 base64 音频:
```js
const audioBase64 = res.data?.audio
if (audioBase64) {
  const blob = base64ToBlob(audioBase64, 'audio/wav')
  const url = URL.createObjectURL(blob)
  audioEl = new Audio(url)
  await audioEl.play()
}
```

### 修复 3: 面试题目显示（Bug 3）

**文件**: `frontend-new/src/views/StageView.vue`

修改 `init()` 函数中读取题目的逻辑:
```js
const cr = data.current_round
const q = cr ? (cr.stem || cr.question) : (data.current_question || data.question)
```

### 修复 4 & 5 & 6: 用户资料编辑 + 头像 + 用户名（Bug 4/5/6）

#### 后端新增

**文件**: `backend/app/api/user.py`
- 新增 `PUT /user/profile` 接口 — 更新用户名
- 新增 `POST /user/avatar` 接口 — 上传头像（接收 multipart file，保存到 `backend/uploads/avatars/`，返回 URL）
- 在 `main.py` 中挂载静态文件目录 `/uploads`

**文件**: `backend/app/services/user.py`
- 新增 `update_profile(db, user_id, username)` 方法
- 新增 `update_avatar(db, user_id, avatar_url)` 方法

**文件**: `backend/app/schemas/user.py`
- 新增 `UpdateProfileSchema(username: str)`

#### 前端新增

**文件**: `frontend-new/src/api/index.js`
- 新增 `updateProfile(data)` → `PUT /user/profile`
- 新增 `uploadAvatar(file)` → `POST /user/avatar`

**文件**: `frontend-new/src/views/DashboardView.vue`
- 替换 `goProfile()` 占位函数，弹出编辑资料对话框（用户名输入 + 头像上传）
- 替换 `goPassword()` 占位函数，弹出修改密码对话框（旧密码 + 新密码 + 确认密码）
- 头像支持点击上传，用 `<input type="file" accept="image/*">` + `URL.createObjectURL` 预览
- 对话框用 Element Plus `el-dialog` + `el-form`

**文件**: `frontend-new/src/stores/user.js`
- 新增 `updateProfile` action，调用 API 后更新本地 user 状态

### 修复 7: 报告能力维度数据（Bug 7）

**文件**: `backend/app/services/interview.py` — `_generate_report` 方法
- 从 `radar_data` 派生 `abilities` 字段:
```python
"abilities": [
    {"name": "技术正确性", "score": avg_scores["technical"], "description": "..."},
    {"name": "回答完整性", "score": avg_scores["completeness"], "description": "..."},
    {"name": "逻辑表达", "score": avg_scores["expression"], "description": "..."},
    {"name": "实战扩展", "score": avg_scores["practical"], "description": "..."},
]
```
- `summary` 改为基于实际分数动态生成

**文件**: `backend/app/services/report.py` — 实时生成报告部分
- 同样添加 `abilities` 字段
- `avg_scores` 填入合理默认值 `[72, 68, 70, 65]`（非空）

### 修复 8: 注册字段对齐（Bug 8）

**文件**: `frontend-new/src/views/RegisterView.vue`

修改 form 数据结构:
```js
const form = ref({
  username: '',
  email: '',
  password: '',
  confirm_password: '',  // 新增
  verify_code: '',       // verifyCode → verify_code
})
```
- 表单增加"确认密码"输入框
- 验证码字段名改为 `verify_code`
- 密码验证规则提示更新（需包含大小写字母+数字，8-20位）

---

## 验证步骤

1. **注册**: 填写用户名/邮箱/密码/确认密码/验证码 → 注册成功 → 自动登录
2. **面试流程**: 配置页选岗位+难度 → 开始 → 题目显示 → TTS 播放 → 提交回答 → 不报 500 → 评分返回 → 下一题
3. **用户资料**: 仪表盘 → 编辑资料 → 改用户名 → 保存 → 界面更新 → 上传头像 → 头像显示 → 修改密码 → 成功
4. **面试报告**: 完成面试 → 查看报告 → 雷达图有数据 → 维度卡片有描述 → 薄弱点有内容
