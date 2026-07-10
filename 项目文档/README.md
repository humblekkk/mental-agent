# Emotion Companion AI · 小陪

> 长程记忆型语音情绪陪伴智能体原型系统
> 面向 AI 辅助开发 / Vibe Coding / 工程训练

## 1. 项目定位

**小陪 Emotion Companion AI** 是一个面向日常情绪支持场景的 AI 陪伴系统。系统通过长期记忆、情绪陪伴对话、风险识别、语音节奏控制和成长记录，帮助用户获得更连续、更温和、更有边界感的情绪支持体验。

本项目的目标不是替代心理咨询师、精神科医生或任何专业医疗服务，而是作为一个**非临床、低门槛、可解释、可控的情绪陪伴原型系统**。

## 2. 当前状态

✅ **Phase 1-3 全部完成** — 可演示全栈原型

| 能力 | 状态 |
|------|------|
| JWT 认证 (bcrypt) | ✅ |
| LLM 对话 (DeepSeek/Qwen/OpenAI) | ✅ |
| 双通道风险检测 (关键词 + LLM) | ✅ Level 3 F1=1.00 |
| 长程记忆 — LLM 抽取 + 语义检索 | ✅ Recall@5=71.7% |
| 记忆时间衰减 (Ebbinghaus) | ✅ |
| 情绪模式分析 + 成长记录 | ✅ |
| 语音输入 (Web Speech API) + 输出 (Edge-TTS) | ✅ |
| 动态语音节奏控制 | ✅ |
| 回复风格学习 (style_logs) | ✅ |
| 前端 5 页面 21 组件 | ✅ |
| Vitest 57 tests | ✅ |
| Docker 部署 | ✅ |
| 技术报告 | ✅ `项目文档/technical-report.md` |

## 3. 快速启动

### 环境要求
- Python 3.12+, Node.js 20+, MySQL 8.0

### 1. 配置环境变量
```bash
cp backend/.env.example backend/.env
# 编辑 backend/.env，填入 LLM_API_KEY
```

### 2. 初始化数据库
```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
python seed.py
```

### 3. 启动服务
```bash
# 终端 1 — 后端 (http://127.0.0.1:8000)
cd backend && uvicorn app.main:app --reload

# 终端 2 — 前端 (http://127.0.0.1:5173)
cd frontend && npm install && npm run dev
```

### 4. Docker 一键启动
```bash
docker compose up -d
```

### 5. 测试账号
- 用户名: `demo@example.com` / 密码: `demo`

## 4. 技术栈

| 层 | 技术 |
|----|------|
| 前端 | Vue 3 + TypeScript + Vite + Pinia + Vue Router + TailwindCSS + ECharts |
| 后端 | FastAPI + SQLAlchemy 2.0 + Pydantic v2 + Alembic |
| 数据库 | MySQL 8.0 (utf8mb4) |
| LLM | DeepSeek / Qwen / OpenAI 统一客户端 |
| Embedding | sentence-transformers (paraphrase-multilingual-MiniLM-L12-v2) |
| 语音 | Web Speech API (ASR) + Edge-TTS |
| 测试 | Vitest + @vue/test-utils |
| 部署 | Docker Compose (Nginx + Uvicorn + MySQL) |

## 5. 文档结构

```text
项目文档/
├── README.md                  ← 本文件
├── 01_需求文档.md
├── 02_技术架构.md
├── 03_数据库设计.md
├── 04_API设计.md
├── 05_前端设计.md
├── codex_task.md
├── technical-report.md        ← 技术报告 (评测数据、消融实验)
├── phase2_handoff.md
└── devlog/                    ← 每日开发记录
    ├── day1-auth.md
    ├── day2-llm.md
    ├── day3-growth-pattern.md
    ├── day5-memory-system.md
    ├── day6-voice.md
    ├── day7-quality-deploy.md
    ├── day8-polish.md
    └── phase3-enhancement.md
```

## 6. 核心模块

| 模块 | 核心实现 |
|------|---------|
| 长程记忆引擎 | LLM 抽取 → embedding 编码 → 语义检索 → Ebbinghaus 衰减 |
| 情绪陪伴对话 | LLM chat + 记忆上下文注入 + 风格偏好适配 |
| 风险检测 | 双通道：关键词规则 (高召回) + LLM 分类 (高精度) → max |
| 情绪模式分析 | conversations 聚合 + LLM pattern 分析 |
| 语音交互 | Web Speech ASR → Edge-TTS + SSML rate 控制 |
| 语音节奏控制 | 多因子动态延迟: emotion × 强度 × 消息长度 × 夜间模式 |
| 用户成长页 | 真实 DB 统计: 情绪趋势、压力来源、正向变化 |

## 7. 非临床边界

系统必须始终遵守以下边界：

- 不进行心理诊断
- 不判断用户是否患有某种精神疾病
- 不提供治疗方案
- 不提供用药建议
- 不替代精神科医生、心理咨询师或心理热线
- Level 3 危机 → 引导联系专业资源 (12356 热线)

## 8. 关键指标

| 指标 | 数值 |
|------|------|
| 语义检索 Recall@5 | 71.7% (关键词基线 15.8%) |
| 风险检测准确率 | 90.0% |
| Level 3 危机 F1 | 1.00 |
| 情绪分类准确率 | 96.7% |
| 前端测试 | 57/57 通过 |

## 9. 下一步方向

- 向量数据库迁移 (Milvus/Qdrant)
- 多模态情绪识别 (语音语调分析)
- 个性化微调
- 多轮对话状态追踪
