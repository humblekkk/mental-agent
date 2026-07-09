# Day 5 — 长期记忆系统

**日期:** 2026-07-08  
**状态:** ✅ 完成

## 背景

Phase 3 Day 2 实现了 LLM 主对话，但记忆系统仍停留在基础 CRUD。Day 5 的目标是让"小陪"具备自动记忆能力：
1. 对话时检索相关记忆，在回复中自然提及
2. 对话后自动抽取有价值的用户信息，存入长期记忆

## 实现方案

### 1. 关键词检索 (`retrieve_relevant_memories`)

在没有 embedding 向量数据库的情况下，采用**中文分词 + 关键词重叠评分**：

```
score = matched_keywords × importance
```

- `_tokenize_chinese()`: 按标点/空格分词，过滤单字和停止词（60+ 中文停止词）
- 对用户消息和每一条记忆的 content 做交叉匹配
- 无匹配时降级为 top-N by importance
- 默认返回 top-5

### 2. LLM 自动抽取 (`extract_memories_with_llm`)

- 复用已有的 `MEMORY_EXTRACTION_PROMPT`（定义 5 种记忆类型 + 输出格式）
- 使用 `llm_client.chat()` 而非 `json_chat()`，因为 prompt 输出的是 JSON 数组 `[...]`，而 `json_chat()` 使用 `response_format: json_object` 只接受 `{...}`
- 鲁棒解析器 `_parse_memory_json()` 处理三种格式：
  - 纯 JSON 数组
  - Object-wrapped: `{"memories": [...]}`
  - Markdown fenced JSON
- 验证 type（必须在 MEMORY_META 中）、content（≥4 字符）、importance（clamp 1-5）
- 每次最多提取 3 条

### 3. 批量保存 + 去重 (`save_extracted_memories`)

- 精确 content 匹配判断重复
- 已存在 → 仅提升 importance（如果新评分更高）
- 新记忆 → 插入，记录 `source_conversation_id`
- 单次 commit，批量 refresh

### 4. 聊天管线集成

`create_chat_turn()` 修改前 vs 修改后：

| 步骤 | 修改前 | 修改后 |
|------|--------|--------|
| 记忆检索 | `ORDER BY importance DESC LIMIT 3` | `retrieve_relevant_memories()` 关键词打分 |
| 记忆抽取 | ❌ 无 | ✅ 每轮对话后自动抽取 |

## 关键代码

### memory_service.py 新增方法

```python
def retrieve_relevant_memories(db, *, user_id, message, limit=5) -> list[Memory]
def extract_memories_with_llm(conversation_text: str) -> list[dict]
def save_extracted_memories(db, *, user_id, memories, source_conversation_id=None) -> list[Memory]
```

### chat_service.py 改动

```python
# 旧: 简单 top-3 查询
memories = db.scalars(
    select(Memory).where(...).order_by(desc(Memory.importance)).limit(3)
)

# 新: 关键词检索
memories = retrieve_relevant_memories(db, user_id=user_id, message=message, limit=3)

# 新: 对话后自动抽取
conversation_text = f"用户：{message}\n小陪：{reply}"
extracted = extract_memories_with_llm(conversation_text)
if extracted:
    save_extracted_memories(db, user_id=user_id, memories=extracted, ...)
```

## 验证

```
测试消息: "我最近在准备跳槽到一家AI公司，但是很担心面试过不了，晚上总是失眠睡不着"

→ LLM 回复: 正确识别 stress 情绪，自然提及"跳槽"和"失眠"
→ 检索记忆: [issue] 长期面临项目压力, [profile] 软件工程专业学生, [pattern] 经常在深夜讨论学业压力
→ 自动提取: [issue] 因准备跳槽到AI公司面试压力大，导致长期失眠 (importance=4)  ← 新记忆!
→ 后续消息: "面试时间快到了，我还是很紧张" → 新记忆被正确检索
→ 去重验证: 两次对话后共 6 条记忆，无重复
```

## 改动文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `backend/app/services/memory_service.py` | 重写 | +150 行，3 个新方法 + 中文分词 + 停止词 |
| `backend/app/services/chat_service.py` | 修改 | 集成检索 + 抽取，移除旧查询 |

## 注意事项

- 记忆抽取依赖 LLM（没有 LLM 时自动跳过，不影响聊天）
- 每轮对话增加 1 次额外 LLM 调用（抽取），总耗时增加约 0.5-1s
- 去重基于精确 content 匹配，不会合并语义相同但表述不同的记忆（可后续用 embedding 改进）
- 关键词检索是轻量方案，embedding 向量检索可作为 Phase 4 优化项
