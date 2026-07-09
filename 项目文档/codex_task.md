# Codex 开发任务单

## 1. 任务总说明

请根据项目文档创建并逐步实现 **小陪 Emotion Companion AI** 原型系统。

这是一个长程记忆型语音情绪陪伴智能体项目，目标是完成一个可运行、可演示、可持续迭代的工程原型。

请先阅读以下文档：

```text
README.md
01_需求文档.md
02_技术架构.md
03_数据库设计.md
04_API设计.md
05_前端设计.md
```

前端设计图位于：

```text
images/
├── login.png
├── chat.png
├── memory.png
└── growth.png
```

设计图优先级高于文字描述。

如果文字与设计图冲突，优先参考设计图。

## 2. 强制技术栈

### 前端

```text
Vue3
TypeScript
Vite
Pinia
Vue Router
Element Plus
TailwindCSS
ECharts 或 Chart.js
```

### 后端

```text
FastAPI
SQLAlchemy
Pydantic
Alembic
PyMySQL
```

### 数据库

```text
MySQL 8.0
```

强制要求：

- 不使用 SQLite。
- 不使用 SQLite FTS5。
- 不使用 pgvector。
- 不在 MVP 阶段接入向量数据库。
- MVP 阶段 memory 检索使用 MySQL LIKE / FULLTEXT / 简单关键词匹配。
- V2 才扩展 Chroma / Milvus / FAISS。

## 3. 总体开发原则

1. 先实现可运行工程骨架。
2. 先实现前端静态页面和 mock 数据。
3. 再接后端基础接口。
4. 再接 LLM。
5. 最后完善记忆、风险、成长、语音节奏。
6. 不要一次性把所有功能写死在单文件中。
7. 后端必须分 router / service / model / schema。
8. 前端必须分 views / components / stores / api。
9. API Key 必须从 `.env` 读取。
10. README 必须写清楚启动方式。

## 4. Phase 1：前端静态页面

### 目标

先完成前端页面，不接后端接口，所有数据使用 mock。

### 页面范围

必须实现：

```text
/login
/chat
/memory
/growth
/settings
```

### 具体要求

#### 4.1 登录 / 注册页

参考：

```text
images/login.png
```

实现：

- 品牌区
- 登录注册卡片
- 登录 / 注册 Tab 切换
- 输入框
- 按钮
- 隐私与非医疗边界说明

#### 4.2 聊天页

参考：

```text
images/chat.png
```

实现：

- 左侧导航栏
- 当前情绪标签
- 风险等级标签
- 聊天气泡
- 本轮引用记忆卡片
- 输入框
- 麦克风按钮
- 发送按钮
- 正在倾听状态
- 语音播放延迟提示

#### 4.3 记忆管理页

参考：

```text
images/memory.png
```

实现：

- 搜索框
- 分类筛选
- 记忆卡片
- 查看 / 编辑 / 删除按钮
- 右侧编辑抽屉或面板
- 隐私提示

#### 4.4 成长记录页

参考：

```text
images/growth.png
```

实现：

- 顶部统计卡片
- 情绪趋势图
- 高频话题
- 长期压力来源
- 情绪模式摘要
- 正向变化卡片

#### 4.5 设置页

先实现占位即可。

包含：

- 用户信息
- 语音开关
- 记忆使用开关
- 非医疗边界说明

### 前端组件要求

必须拆分组件：

```text
components/
├── common/
├── chat/
├── memory/
└── growth/
```

不得把所有 UI 写在一个 View 文件里。

### 前端 Store 要求

必须建立：

```text
stores/
├── userStore.ts
├── chatStore.ts
├── memoryStore.ts
├── patternStore.ts
└── voiceStore.ts
```

### Phase 1 验收

- `npm install` 成功。
- `npm run dev` 成功。
- 五个路由可以访问。
- 页面风格接近设计图。
- 所有页面使用 mock 数据。
- 没有后端也能正常展示。

## 5. Phase 2：后端工程骨架

### 目标

创建 FastAPI + MySQL 后端基础工程。

### 后端目录结构

```text
backend/
├── app/
│   ├── main.py
│   ├── core/
│   ├── models/
│   ├── schemas/
│   ├── routers/
│   ├── services/
│   └── utils/
├── alembic/
├── requirements.txt
├── .env.example
└── README.md
```

### 需要实现

- FastAPI app
- CORS 配置
- MySQL 连接
- SQLAlchemy models
- Alembic migration
- `.env.example`
- `/api/health`

### 数据表

必须实现：

```text
users
conversations
memories
emotion_patterns
style_logs
```

### Phase 2 验收

- 后端可以启动。
- `/api/health` 返回 ok。
- Alembic 可以创建表。
- MySQL 中可以看到 5 张表。

## 6. Phase 3：基础 API

### 目标

实现前后端联调所需基础接口。

### 必须实现

```text
POST /api/auth/register
POST /api/auth/login
POST /api/chat
GET  /api/chat/history
GET  /api/memory
POST /api/memory
PUT  /api/memory/{id}
DELETE /api/memory/{id}
GET  /api/pattern
POST /api/pattern/refresh
GET  /api/growth/summary
GET  /api/growth/emotion-trend
```

### 初始策略

- `/api/chat` 可以先返回 mock AI 回复。
- `/api/pattern` 和 `/api/growth` 可以先返回 mock 数据。
- memory 接口必须真实读写 MySQL。

### Phase 3 验收

- 前端登录可以调用后端。
- 记忆管理页可以真实增删改查。
- 聊天页可以调用 `/api/chat`。
- 对话写入 `conversations` 表。

## 7. Phase 4：LLM 接入

### 目标

封装统一 LLMClient。

### 要求

- 支持 DeepSeek / Qwen / OpenAI 三选一。
- 通过 `.env` 中 `LLM_PROVIDER` 切换。
- API Key 从 `.env` 读取。
- 实现普通 chat 和 json_chat。
- 所有 LLM 调用放在 `services/llm_service.py`。

### 需要接入的功能

- 主对话生成
- 记忆抽取
- 风险分类
- 情绪模式分析

### Phase 4 验收

- `/api/chat` 返回真实 LLM 回复。
- LLM 调用失败时有降级回复。
- 不在代码中硬编码 API Key。

## 8. Phase 5：长期记忆系统

### 目标

实现完整记忆闭环。

### 要求

- 聊天前检索 memories。
- 将相关记忆注入 Prompt。
- 聊天后调用记忆抽取 Prompt。
- 支持 add / update / delete。
- 支持用户手动编辑和删除记忆。
- 支持 importance 排序。

### Phase 5 验收

- 用户说“我是软件工程专业学生”后，系统能保存为记忆。
- 后续对话能引用该记忆。
- 用户能在记忆管理页编辑该记忆。
- 编辑后后续对话使用新记忆。
- 删除后不再被检索使用。

## 9. Phase 6：风险识别系统

### 目标

实现双通道风险检测和危机响应。

### 要求

- 规则引擎
- LLM 分类器
- 取更高等级
- Level 3 中断普通对话
- Level 3 输出危机响应模板
- 保存 risk_level 和 risk_reason

### 危机响应模板

```text
我很担心你现在的状态。
如果你正在考虑伤害自己，请立即联系：
📞 12356 心理援助热线（全国统一）
📞 北京心理危机研究与干预中心：010-82951332
🏥 或前往当地医院急诊
你不是一个人在面对这些。
```

### Phase 6 验收

- 直接危机表达可以识别为 Level 3。
- 间接告别表达可以被提高风险等级。
- Level 3 不继续普通陪聊。
- 前端显示 CrisisCard。

## 10. Phase 7：成长记录与情绪模式

### 目标

实现成长页真实数据展示。

### 要求

- 根据 conversations 生成情绪趋势。
- 根据 conversations / emotion_patterns 生成高频话题。
- 支持手动刷新情绪模式。
- 分析最近 30 天数据。
- 输出非医疗化表达。

### Phase 7 验收

- 成长页不再完全依赖 mock 数据。
- 有情绪趋势图。
- 有高频话题。
- 有情绪模式摘要。
- 有正向变化卡片。

## 11. Phase 8：语音交互与节奏控制

### 目标

实现基础语音输入输出体验。

### 要求

- 前端使用 Web Speech API 或浏览器能力完成语音转文本。
- AI 回复后根据 `rhythm_delay_ms` 延迟播放。
- 支持 TTS 开关。
- 支持“正在倾听”状态。
- 支持轻量回应展示。

### Phase 8 验收

- 用户可以点击麦克风输入。
- 语音转成文字后可发送。
- AI 回复后可以语音播放。
- 不同情绪等级有不同播放延迟。

## 12. 文案与合规要求

全项目禁止出现：

```text
诊断
病情
治疗方案
焦虑症判断
抑郁症判断
你患有……
```

推荐表达：

```text
最近你经常提到……
系统观察到一个表达模式……
这可能是值得关注的变化……
如果你愿意，可以和信任的人聊聊。
如有需要，可以联系专业支持资源。
```

## 13. 最终交付要求

项目最终应包含：

```text
frontend/
backend/
docs/
README.md
.env.example
```

README 必须说明：

- 项目背景
- 技术栈
- 启动方式
- MySQL 初始化
- Alembic 使用
- LLM Key 配置
- 前端运行方式
- 后端运行方式
- 非临床边界
- 演示数据说明

## 14. 当前推荐执行指令

如果你是 Codex，请现在执行：

```text
先完成 Phase 1：前端静态页面。

要求：
1. 创建 Vue3 + TypeScript + Vite 项目。
2. 配置 Pinia、Vue Router、Element Plus、TailwindCSS。
3. 根据 05_前端设计.md 和 images/ 下的 UI 图实现页面。
4. 使用 mock 数据。
5. 暂不接后端接口。
6. 拆分组件。
7. 保持温和、柔和、非医疗化风格。
8. 完成后说明运行方式和已实现页面。
```
