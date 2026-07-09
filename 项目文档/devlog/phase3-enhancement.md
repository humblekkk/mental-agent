# Phase 3 增强 — 记忆语义检索 + 去模板化 + 动态节奏 + 时间衰减

日期: 2026-07-09

## 一、记忆语义检索升级

### 新增
- `services/embedding_service.py` — EmbeddingService
  - Lazy-load paraphrase-multilingual-MiniLM-L12-v2 (120MB, 384-dim)
  - encode(), cosine_similarity(), available
  - 降级：sentence-transformers 不可用时不影响系统运行
- Alembic migration: memories 表加 `embedding` TEXT 列

### 改造
- `memory_service.py` — `retrieve_relevant_memories()` 升级为混合语义检索
  - 优先 semantic (cosine similarity × importance × time_decay)
  - 无 embedding 的旧记忆降级为关键词打分
  - 整体不可用时回退关键词匹配
- `memory_service.py` — `save_extracted_memories()` 自动生成 embedding
- `routers/memory.py` — `create_memory` 自动生成 embedding

### 评测结果
| 指标 | 关键词基线 | 语义检索 | 提升 |
|------|----------|---------|------|
| Recall@5 | 15.8% | 71.7% | +55.9pp |
| Precision@5 | 8.0% | 32.0% | +24.0pp |
| Avg Latency | <1ms | 22ms | — |

## 二、style_logs 去模板化

### 改造
- `models/style_log.py` — 添加 `category` (String) + `count` (SmallInteger) 列
- Alembic migration: 20260709_0003
- `services/style_service.py` — 新建
  - `extract_styles_from_reply()` — LLM 分析 AI 回复风格特征
  - `upsert_style()` — 插入或增加 count，超出上限时淘汰低频风格
  - `get_user_styles()` — 返回 top-3 风格偏好供 prompt 注入
- `services/prompts.py` — 新增 STYLE_EXTRACTION_PROMPT
- `services/chat_service.py` — `_llm_reply()` 注入用户风格偏好
- `services/chat_service.py` — `create_chat_turn()` 回复后自动提取风格

### 闭环流程
```
用户消息 → LLM 回复 (注入风格偏好) → 提取回复风格 → 写入 style_logs
                                                    ↓
                                          下次对话注入 prompt
```

## 三、语音节奏动态化

- `chat_service.py` — `_compute_rhythm_delay(emotion, risk_level)`
  - neutral: 1.2s (正常)
  - stress: 2.0s (更慢、更有耐心)
  - crisis: 0.5s (立即响应)
- API 响应新增 `rhythm_delay_ms` 字段
- 前端 `chatStore.sendMockMessage()` 读取并更新 `rhythmDelayMs`
- 前端 `ChatInput` 组件实时使用动态延迟值

## 四、记忆时间衰减

- `memory_service.py` — `_time_decay(memory)`
  - 线性衰减：0天=1.0 → 180天=0.5
  - 应用在 semantic + keyword 两种检索的 scoring 中
  - 旧记忆不会消失，但权重随时间降低（最多降 50%）

## 五、评测体系 + 技术报告

- `tests/evaluation/test_queries.json` — 20 条检索测试查询
- `tests/evaluation/test_risk_messages.json` — 30 条风险检测测试
- `tests/evaluation/run_evaluation.py` — 自动化评测脚本
  - Part A: 记忆检索 Recall@K / Precision@K
  - Part B: 风险检测 Accuracy / F1 per-level
- `项目文档/technical-report.md` — 完整技术报告（~3000字）

## 验证
- ✅ TypeScript 零错误
- ✅ 57/57 Vitest 通过
- ✅ Alembic 3 次 migration 均成功
- ✅ 评测脚本输出量化指标
