# Bug 修复验证计划 — 需要修的bug.md

## 概述

`需要修的bug.md` 中列出的 8 个 bug，所有代码修改已在前一会话中完成并落地。本计划聚焦于**重启后端服务并进行端到端验证**，确保所有修复在实际运行中生效。

---

## 当前状态分析（基于代码审查）

### 已完成的代码修改（已验证存在）

| Bug | 文件 | 修改内容 | 状态 |
|-----|------|----------|------|
| Bug 1（回答 500） | `frontend-new/src/views/StageView.vue#L200-204` | 提交字段改为 `user_answer` / `question_stem` | ✅ 已落地 |
| Bug 1（防御） | `backend/app/services/interview.py#L294` | `len(user_answer or "")` 防 None | ✅ 已落地 |
| Bug 2（TTS 无声） | `frontend-new/src/views/StageView.vue#L91-112` | `playTTS` 处理 base64 音频 → Blob URL | ✅ 已落地 |
| Bug 3（题目不显示） | `frontend-new/src/views/StageView.vue#L298-303` | `init()` 读取 `data.current_round.stem` | ✅ 已落地 |
| Bug 4/5/6（资料/头像/用户名） | `backend/app/api/user.py#L103-162` | 新增 `PUT /profile`、`POST /avatar`、`PUT /password-simple` | ✅ 已落地 |
| Bug 4/5/6（服务层） | `backend/app/services/user.py#L87-119` | `update_profile` / `update_avatar` / `change_password_simple` | ✅ 已落地 |
| Bug 4/5/6（Schema） | `backend/app/schemas/user.py#L88-122` | `UpdateProfileSchema` / `ChangePasswordSimpleSchema` | ✅ 已落地 |
| Bug 4/5/6（静态目录） | `backend/main.py#L79-82` | 挂载 `/uploads` 静态目录 | ✅ 已落地 |
| Bug 4/5/6（前端 API） | `frontend-new/src/api/index.js#L9-15` | `updateProfile` / `uploadAvatar` / `changePasswordSimple` | ✅ 已落地 |
| Bug 4/5/6（前端 Store） | `frontend-new/src/stores/user.js#L14-19,48-51` | `avatar` computed + `patchUser` 方法 | ✅ 已落地 |
| Bug 4/5/6（前端 UI） | `frontend-new/src/views/DashboardView.vue` | 编辑资料 / 头像上传 / 修改密码对话框 | ✅ 已落地 |
| Bug 7（报告数据） | `backend/app/services/interview.py#L475-511` | `_generate_report` 添加 `abilities` 字段 + 动态 summary | ✅ 已落地 |
| Bug 7（实时报告） | `backend/app/services/report.py#L101-150` | 实时生成添加 `abilities` + `avg_scores` 默认值 | ✅ 已落地 |
| Bug 8（注册 422） | `frontend-new/src/views/RegisterView.vue#L16-57` | `verify_code` + `confirm_password` 字段 | ✅ 已落地 |

### 待完成的工作

仅剩**重启后端 + 端到端验证**。后端进程在前一会话末尾被停止，需要重新启动以加载所有新代码。

---

## 执行步骤

### 步骤 1：启动后端服务

**目录**: `d:\work\InterviewPilot\backend`

**命令**（PowerShell）:
```powershell
$env:PYTHONIOENCODING="utf-8"; $env:PYTHONUTF8="1"
python -m uvicorn main:app --host 0.0.0.0 --port 8001
```

**验证点**:
- 控制台输出 `✅ 科大讯飞语音服务已初始化`
- 控制台输出 `✅ DeepSeek AI服务已初始化`
- 控制台输出 `✅ Dify客户端已初始化`
- 无导入错误（ImportError）或语法错误（SyntaxError）
- 监听 `0.0.0.0:8001`

**预期失败处理**:
- 若出现 `ModuleNotFoundError`，按需 `pip install <module>`
- 若端口被占用，先 `Get-Process -Name python | Stop-Process -Force` 再重启

### 步骤 2：确认前端开发服务器运行

**目录**: `d:\work\InterviewPilot\frontend-new`

**命令**:
```powershell
npm run dev
```

**验证点**:
- Vite 输出 `Local: http://localhost:5174/`
- 无编译错误（vue-tsc / vite 编译失败会显示在终端）

### 步骤 3：验证 Bug 8（注册功能）

**操作**:
1. 浏览器打开 `http://localhost:5174/register`
2. 填写用户名（4-16位字母/数字/下划线，不以数字开头）
3. 填写邮箱
4. 点击"获取验证码"
5. 填写密码（8-20位，含大小写+数字）
6. 填写确认密码
7. 填写验证码
8. 点击"立即注册"

**预期**:
- 不再出现 422 错误
- 注册成功后自动登录并跳转到 `/dashboard`

### 步骤 4：验证 Bug 1/2/3（面试流程）

**操作**:
1. 登录已有账号 `zs@test.com` / `Test123456`
2. 进入 `/interview/config`，选择岗位（Java后端/Python后端/前端）和难度（初级/中级/高级）
3. 点击开始面试
4. 跳转到 `/interview/:id` 后观察

**验证 Bug 3（题目显示）**:
- 题目区域应显示第一道面试题文本（打字机效果）

**验证 Bug 2（TTS 语音）**:
- 浏览器应播放 AI 朗读题目的语音
- 若无声，检查浏览器控制台是否有 `TTS 播放失败` 警告
- 检查后端 `/api/v1/interview/synthesize` 是否返回 200 + `{audio: "<base64>"}`

**验证 Bug 1（回答提交）**:
- 切换到"键盘输入"模式，输入一段回答（>30 字符）
- 点击"提交回答"
- 不再出现 500 错误
- 后端返回评分 + 下一题或追问

### 步骤 5：验证 Bug 4/5/6（用户资料）

**操作**:
1. 进入 `/dashboard`
2. 点击头像 → 选择图片 → 上传

**验证 Bug 5（头像更换）**:
- 上传成功后头像立即更新显示
- 后端 `backend/uploads/avatars/` 目录下出现新图片文件
- 刷新页面后头像仍正确显示

**验证 Bug 4/6（用户名修改）**:
1. 点击"编辑资料"按钮
2. 弹出对话框，修改用户名
3. 点击保存

**验证**:
- 用户名在界面顶部和资料卡片同步更新
- 刷新页面后用户名仍为新值

**验证修改密码**:
1. 点击"修改密码"按钮
2. 填写旧密码 + 新密码 + 确认密码
3. 点击保存
4. 退出后用新密码登录验证

### 步骤 6：验证 Bug 7（面试报告）

**操作**:
1. 完成一次完整面试（或直接结束面试）
2. 跳转到 `/report/:id`

**验证点**:
- 雷达图显示 4 个维度（技术正确性/回答完整性/逻辑表达/实战扩展）
- 雷达图有用户得分线和平均分对比线
- "能力多维度分析"卡片显示每个维度的描述文本（不再是空）
- 摘要文本基于实际总分动态生成

---

## 假设与决策

### 假设
1. **MySQL 服务运行中**：本地 MySQL80 服务已启动
2. **Redis 容器运行中**：Docker Desktop 已启动，`interviewpilot-redis` 容器在运行
3. **环境变量已配置**：`backend/.env` 文件包含讯飞/DeepSeek/Dify 的 API Key
4. **前端依赖已安装**：`frontend-new/node_modules` 已存在
5. **测试账号可用**：`zs@test.com` / `Test123456` 仍存在于数据库

### 决策
1. **不重新修改代码**：所有 8 个 bug 的代码修改已验证到位，本次只做重启和验证
2. **使用现有测试账号**：不创建新账号，使用 `zs@test.com` 进行面试/资料/报告验证
3. **注册验证单独做**：注册会创建新用户，验证完成后不影响其他测试
4. **若验证失败**：根据具体错误重新定位问题并修复（不局限于原方案）

---

## 验证清单（完成后逐项确认）

- [ ] 后端启动无错误，监听 8001
- [ ] 前端启动无错误，监听 5174
- [ ] Bug 8：注册成功，自动登录
- [ ] Bug 3：面试题目显示
- [ ] Bug 2：TTS 语音播放
- [ ] Bug 1：回答提交不报 500
- [ ] Bug 5：头像上传成功并显示
- [ ] Bug 4/6：用户名修改成功
- [ ] 修改密码成功
- [ ] Bug 7：报告雷达图 + 维度卡片有真实数据
