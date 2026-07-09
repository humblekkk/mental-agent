# Day 2 改动记录 — LLM 统一客户端 + 主对话接入

> 日期：2026-07-07  
> 关联计划：`C:\Users\21177\.claude\plans\functional-enchanting-puppy.md`

---

## 改动概览

| # | 文件 | 操作 | 说明 |
|---|------|------|------|
| 1 | `backend/requirements.txt` | 修改 | 添加 `openai==1.58.1` |
| 2 | `backend/app/core/config.py` | 修改 | 新增 `llm_provider`, `llm_api_key`, `llm_base_url`, `llm_model` |
| 3 | `backend/.env.example` | 修改 | 添加 LLM 配置段 |
| 4 | `backend/app/services/llm_service.py` | **新建** | 统一 LLMClient：chat() / json_chat() / 降级 fallback |
| 5 | `backend/app/services/prompts.py` | **新建** | 集中管理 4 个 prompt 模板 |
| 6 | `backend/app/services/chat_service.py` | 重写 | LLM 主线 + 关键词规则降级，双通道风险判断 |
| 7 | `backend/app/routers/health.py` | 修改 | /api/health 显示真实 LLM 状态 |
| 8 | `frontend/src/stores/chatStore.ts` | 修改 | 移除 mock 初始数据，动态 user_id，新增 loadHistory |
| 9 | `frontend/src/views/ChatView.vue` | 修改 | onMounted 加载历史消息 |

---

## 详细设计

### LLMClient (`llm_service.py`)

```
┌─────────────────────────────────────────┐
│              LLMClient                  │
│                                         │
│  chat(messages) → str                   │
│    ├─ LLM available? → OpenAI API       │
│    └─ LLM down?    → random fallback    │
│                                         │
│  json_chat(messages) → dict             │
│    ├─ LLM available? → response_format  │
│    │                   {"type":"json"}  │
│    └─ LLM down?    → default analysis   │
│                                         │
│  available: bool (has api_key?)         │
└─────────────────────────────────────────┘
```

- 基于 OpenAI SDK，兼容 DeepSeek / Qwen / OpenAI
- 通过 `.env` 中 `LLM_PROVIDER` + `LLM_BASE_URL` 切换
- 调用失败不抛异常，静默降级到 fallback

### 双通道风险分析 (`chat_service.py`)

```
用户消息
    │
    ├─→ 关键词扫描 (always)  → risk_floor
    │
    ├─→ LLM json_chat (if available) → llm_result
    │
    └─→ max(risk_floor, llm_result.risk_level)
              │
              ├─ risk >= 3 → 危机模板 (不调用 LLM 回复)
              └─ risk < 3  → LLM 回复 / 规则降级
```

### Prompt 模板 (`prompts.py`)

| 模板 | 用途 | 用法 |
|------|------|------|
| `SYSTEM_PROMPT` | 小陪角色设定 | 每次 LLM 对话的 system message |
| `EMOTION_ANALYSIS_PROMPT` | 情绪分析 + 风险分类 | json_chat，输出 {emotion, emotion_score, risk_level, risk_reason} |
| `MEMORY_EXTRACTION_PROMPT` | 从对话中抽取记忆 | Day 5 将使用 |
| `PATTERN_ANALYSIS_PROMPT` | 情绪模式分析 | Day 8 将使用 |

---

## 验收结果

| 检查项 | 状态 |
|--------|------|
| openai SDK 安装 | ✅ |
| 后端启动正常加载 llm_service | ✅ |
| /api/health 返回 llm_provider 状态 | ✅ (null — 无 Key 时正确) |
| 聊天 — 情绪识别（关键词降级） | ✅ stress 识别正确 |
| 聊天 — 记忆上下文检索 | ✅ 3 条记忆注入回复 |
| 聊天 — 规则引擎降级回复 | ✅ 自然中文回复 |
| 无 API Key 时不崩溃 | ✅ 自动切换规则引擎 |

> **⚠️ 待用户配置**: 在 `backend/.env` 中填入 `LLM_API_KEY` 即可启用 LLM。DeepSeek Key 获取：https://platform.deepseek.com

---

## 下一步

Day 3: 后端 Growth/Pattern 真实查询 + 前端 Store 改造
