# Phase 4 计划 — 生产化 + 高级特性

> 规划日期: 2026-07-10
> 预计工期: 2-3 周 (10-15 个工作日)
> 前置条件: Phase 1-3 全部完成

## 目标概述

Phase 4 的核心目标是将"可演示原型"提升为**接近生产级的系统**，同时补充差异化高级特性。分为两条主线：

- **主线 A: 生产化** — 可靠性、安全性、可观测性、自动化
- **主线 B: 高级特性** — 向量数据库、多模态、对话增强、反馈闭环

---

## Sprint 1: 基础设施升级 (Day 1-3)

### 1.1 向量数据库迁移 → Qdrant

**动机**: 当前 embedding 存在 MySQL JSON 列，cosine similarity 在 Python 层计算，无法 scaling。Qdrant 比 Milvus 更轻量、Python SDK 更成熟、支持 Docker 单机部署。

**任务**:
- [ ] Docker Compose 添加 Qdrant 服务
- [ ] 新建 `vector_store.py` — Qdrant 客户端封装 (collection 管理、upsert、search)
- [ ] 新建 Alembic migration — memories 表添加 `qdrant_id` 列 (关联 Qdrant point)
- [ ] `embedding_service.py` — 保留本地 embedding 生成，search 逻辑迁移到 Qdrant
- [ ] `memory_service.py` — `retrieve_relevant_memories()` 改用 Qdrant search
- [ ] 数据迁移脚本：扫描现有 memories，批量 upsert 到 Qdrant
- [ ] 保持降级策略：Qdrant 不可用时 fallback 回内存 cosine 计算

**指标目标**:
| 指标 | 当前 (MySQL) | 目标 (Qdrant) |
|------|-------------|---------------|
| 检索延迟 (1000条) | ~200ms | <50ms |
| Recall@5 | 71.7% | ≥75% (Qdrant 自带更好的相似度算法) |
| 支持记忆量 | ~1万 | 10万+ |

### 1.2 结构化日志 + 基础监控

**动机**: 当前只有 `logging.getLogger()` 打印到 stdout，缺少结构化日志、请求追踪、错误聚合。

**任务**:
- [ ] 引入 `structlog` — JSON 格式结构化日志
- [ ] 每个请求注入 `request_id` (middleware 生成 uuid)
- [ ] Chat/Memory/Voice 关键路径埋点：耗时、成功/失败、token 用量
- [ ] 错误日志增加 traceback + request context
- [ ] 新增 `GET /api/health` 增强：返回 Qdrant 连接状态、embedding 模型状态
- [ ] (可选) Prometheus metrics endpoint `/api/metrics` — 请求计数、延迟分布、错误率

### 1.3 安全加固

**动机**: 当前缺少速率限制、输入长度校验、内容安全审查。

**任务**:
- [ ] 引入 `slowapi` — 基于 IP 的速率限制
  - `/api/chat/` — 30 req/min
  - `/api/auth/login` — 10 req/min
  - `/api/voice/synthesize` — 20 req/min
- [ ] Chat/Settings 等接收用户输入的端点增加 Pydantic `max_length` 校验
- [ ] `chat_service.py` 增加用户输入内容安全预检 (敏感词过滤 / LLM safety check)
- [ ] `.env` 敏感配置审计 — 确保所有 key/secret 不在代码中硬编码

---

## Sprint 2: 自动化 + 测试覆盖 (Day 4-5)

### 2.1 CI/CD Pipeline (GitHub Actions)

**任务**:
- [ ] `.github/workflows/ci.yml`
  - Backend: Python 3.12, pip install, ruff lint, pytest
  - Frontend: Node 20, npm ci, TypeScript check, vitest
- [ ] `.github/workflows/deploy.yml` (手动触发)
  - Build Docker images → push to registry
  - SSH 到服务器 → docker compose pull && up -d
- [ ] pre-commit hooks: ruff format + ruff check

### 2.2 后端单元测试

**动机**: 当前仅有前端 57 个 Vitest 测试，后端零测试。

**任务**:
- [ ] 搭建 pytest + httpx (TestClient) + fixtures (test DB)
- [ ] 核心 service 单元测试:
  - `test_auth_service.py` — 注册、登录、JWT 验证
  - `test_chat_service.py` — send + turn + risk_detect (mock LLM)
  - `test_memory_service.py` — extract、retrieve、dedup、decay
  - `test_voice_service.py` — voice list, TTS synthesize (mock edge-tts)
- [ ] API 集成测试 (TestClient):
  - `test_auth_api.py` — 完整 auth 流程
  - `test_chat_api.py` — 发送消息 + 验证返回结构
- [ ] 目标覆盖率: ≥70% 核心业务逻辑

### 2.3 前端 E2E 测试 (Playwright)

**任务**:
- [ ] 安装 Playwright + 配置
- [ ] 核心流程 E2E:
  - 登录 → 发送消息 → 收到回复 → 查看记忆 → 查看成长页
  - 语音输入 → 自动填入 → 发送
  - 设置页修改昵称 → 保存 → 验证
- [ ] CI 中集成 Playwright (headless)

---

## Sprint 3: 高级特性 (Day 6-9)

### 3.1 多模态情绪识别 — 语音语调分析

**动机**: 当前仅对文本做情绪分析，语音通道的语调信息 (语速、音高、音量) 完全未使用。

**任务**:
- [ ] 调研选型: librosa / parselmouth / openSMILE / 云端 API
  - 推荐: librosa (开源、Python 生态好) + parselmouth (音高提取)
- [ ] 新建 `voice_emotion_service.py`
  - 提取声学特征: 基频 (F0)、语速、能量、MFCC
  - 映射到情绪维度: valence (正负) / arousal (高低) / dominance
- [ ] 与文本情绪融合:
  - 文本情绪 (LLM 分类) × 语音情绪 → 加权融合
  - 特别关注: 文本平静 + 语音紧张 → 可能隐藏风险
- [ ] `ChatMessage.vue` 录音时展示实时波形 (可选，增强体验)
- [ ] `voice_store.ts` 传递音频特征到后端

**指标目标**:
| 场景 | 纯文本 | 文本+语音 |
|------|--------|----------|
| 隐藏风险检出 | 70% | ≥85% |
| 情绪识别准确率 | 96.7% | — (已有基线) |

### 3.2 多轮对话状态追踪

**动机**: 当前每条消息独立处理，LLM 缺乏对多轮对话结构的理解 (话题切换、未完成话题、用户意图演化)。

**任务**:
- [ ] 新建 `conversation_state.py` — 对话状态追踪
  - 话题分类 (闲聊 / 倾诉 / 求助 / 日常)
  - 话题切换检测
  - 未完成话题队列 (用户提到但未深入的话题)
- [ ] `chat_service.py` 升级:
  - 每次回复前注入对话状态 context
  - 话题切换时主动总结上一话题
  - 未完成话题在合适时机温柔回访 ("对了，你之前提到...")
- [ ] prompt 模板升级: 新增 `CONVERSATION_STATE_PROMPT` 引导 LLM 关注对话结构

### 3.3 记忆总结与归并

**动机**: 当前记忆只增不减 (去重仅限完全相同的 fact)，随着使用增长会出现大量相似记忆碎片。

**任务**:
- [ ] `memory_service.py` 新增 `summarize_related_memories()`
  - Qdrant 聚类: 检索相似度 >0.85 的记忆组
  - LLM 归并: "将以下相关记忆合并为一条更完整的表达"
  - 旧记忆标记 `status='merged'`，新记忆保留合并后的版本
- [ ] 触发时机: 用户每次对话结束后，后台异步检查是否有可归并的记忆组
- [ ] SettingsView 新增"记忆管理"入口: 查看/手动合并/删除记忆

---

## Sprint 4: 用户反馈 + 打磨 (Day 10-12)

### 4.1 用户反馈闭环

**动机**: 当前系统无法知道回复质量如何，无法持续改进。

**任务**:
- [ ] 新建 `feedback` 表 (id, user_id, conversation_id, message_id, rating 1-5, comment, created_at)
- [ ] ChatMessage 添加隐形评分按钮 (👍👎，hover 才显示，不打扰)
- [ ] 新建 `POST /api/feedback` — 记录用户评分
- [ ] 新建 `services/feedback_service.py` — 反馈聚合、低分分析
- [ ] SettingsView 新增"反馈统计"卡片 (可选)

### 4.2 性能优化

**任务**:
- [ ] 前端:
  - Vite code splitting: 路由懒加载 (memory/growth/settings 页面)
  - 图片/字体资源优化 (压缩、webp)
  - ChatView 虚拟滚动 (消息超过 200 条时)
- [ ] 后端:
  - Redis 缓存: 热门记忆、用户风格偏好 (TTL 5min)
  - LLM 调用超时 + 重试策略 (当前无重试)
  - DB 连接池优化 (pool_size + max_overflow)

### 4.3 移动端适配基础

**任务**:
- [ ] TailwindCSS responsive 断点审查
- [ ] 移动端导航: 底部 TabBar (替代侧边栏)
- [ ] ChatInput 移动端优化 (键盘弹起不遮挡)
- [ ] VoiceButton 移动端适配 (touch events)

---

## 任务总览

| Sprint | 天数 | 主题 | 任务数 |
|--------|------|------|--------|
| Sprint 1 | Day 1-3 | 向量DB + 日志 + 安全 | 3 大项 |
| Sprint 2 | Day 4-5 | CI/CD + 测试 | 3 大项 |
| Sprint 3 | Day 6-9 | 多模态 + 对话追踪 + 记忆归并 | 3 大项 |
| Sprint 4 | Day 10-12 | 反馈 + 性能 + 移动端 | 3 大项 |

## 优先级矩阵

```
                    高影响
                      │
      ┌───────────────┼───────────────┐
      │ Sprint 1      │ Sprint 3      │
      │ 向量DB 安全    │ 多模态 对话    │
      │               │ 记忆归并      │
      │               │               │
低 ───┼───────────────┼───────────────┼─── 高
成本  │               │               │ 成本
      │ Sprint 2      │ Sprint 4      │
      │ CI/CD 测试     │ 反馈 性能     │
      │               │ 移动端        │
      │               │               │
      └───────────────┼───────────────┘
                      │
                    低影响
```

**建议执行顺序**: Sprint 1 → Sprint 2 → Sprint 3 → Sprint 4
(先打基础，再做特性，最后打磨)

## 风险与依赖

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| Qdrant 学习曲线 | 中 | 使用 Qdrant Cloud 或 Docker 单机，Python SDK 文档完善 |
| 语音情绪特征提取精度 | 中 | 先用开源模型验证可行性，效果不佳可暂降级为纯文本 |
| 多模态增加延迟 | 低 | 语音分析异步执行，不阻塞对话响应 |
| E2E 测试维护成本 | 中 | 只覆盖 3-5 个核心流程，不追求覆盖率 |
| LLM API 费用增长 | 低 | 记忆归并等批量任务使用便宜的模型 (DeepSeek) |

## 完成标准

- [ ] Qdrant 生产可用，Recall@5 ≥75%
- [ ] 后端测试覆盖率 ≥70%
- [ ] CI/CD 流水线绿灯
- [ ] 速率限制生效
- [ ] 结构化日志可查询
- [ ] 语音情绪分析 demo 可用
- [ ] 记忆归并功能可用
- [ ] 用户反馈收集流程闭环
- [ ] 移动端基础适配
- [ ] Phase 4 技术报告更新
