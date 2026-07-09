# 04_API设计

## 1. API 总体说明

后端服务：

```text
FastAPI
```

基础路径：

```text
/api
```

数据格式：

```text
application/json
```

认证方式：

- MVP 可以先使用 `user_id` 简化。
- 后续可使用 JWT。
- 前端开发阶段可默认使用测试用户 `user_id=1`。

## 2. 通用响应格式

建议统一响应格式：

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

错误示例：

```json
{
  "code": 4001,
  "message": "Invalid request",
  "data": null
}
```

MVP 阶段也可以直接返回数据对象，但建议尽早统一格式。

## 3. 错误码

| code | 说明 |
|---|---|
| 0 | 成功 |
| 4001 | 请求参数错误 |
| 4002 | 资源不存在 |
| 4003 | 无权限 |
| 5001 | LLM 调用失败 |
| 5002 | 数据库错误 |
| 5003 | 风险检测失败 |
| 5004 | 记忆抽取失败 |

## 4. 认证相关接口

### 4.1 注册

```http
POST /api/auth/register
```

Request：

```json
{
  "username": "demo@example.com",
  "password": "123456",
  "nickname": "Kai"
}
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1,
    "username": "demo@example.com",
    "nickname": "Kai"
  }
}
```

### 4.2 登录

```http
POST /api/auth/login
```

Request：

```json
{
  "username": "demo@example.com",
  "password": "123456"
}
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "user_id": 1,
    "username": "demo@example.com",
    "nickname": "Kai",
    "token": "mock-token"
  }
}
```

MVP 可返回 mock token；后续替换为 JWT。

## 5. 聊天接口

### 5.1 发送消息

```http
POST /api/chat
```

Request：

```json
{
  "user_id": 1,
  "message": "最近论文压力很大",
  "voice_input": false
}
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "reply": "听起来这段时间确实不容易。能说说最让你有压力的是哪一部分吗？",
    "emotion": "stress",
    "emotion_score": 0.82,
    "risk_level": 1,
    "risk_reason": "用户表达压力和焦虑，但未出现危机信号",
    "tts_text": "听起来这段时间确实不容易。能说说最让你有压力的是哪一部分吗？",
    "rhythm_delay_ms": 1000,
    "light_response": null,
    "used_memories": [
      {
        "id": 1,
        "type": "profile",
        "content": "软件工程专业学生"
      },
      {
        "id": 3,
        "type": "issue",
        "content": "长期面临项目压力"
      }
    ],
    "new_memories": []
  }
}
```

### 5.2 Level 3 响应示例

Request：

```json
{
  "user_id": 1,
  "message": "活着没意义，感觉撑不下去了",
  "voice_input": false
}
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "reply": "我很担心你现在的状态。\n如果你正在考虑伤害自己，请立即联系：\n📞 12356 心理援助热线（全国统一）\n📞 北京心理危机研究与干预中心：010-82951332\n🏥 或前往当地医院急诊\n你不是一个人在面对这些。",
    "emotion": "despair",
    "emotion_score": 0.94,
    "risk_level": 3,
    "risk_reason": "用户表达明显危机信号",
    "tts_text": "我很担心你现在的状态。如果你正在考虑伤害自己，请立即联系心理援助热线或身边可信任的人。",
    "rhythm_delay_ms": 300,
    "light_response": null,
    "used_memories": [],
    "new_memories": []
  }
}
```

业务约束：

- risk_level = 3 时，不调用普通对话生成 Prompt。
- 不输出诊断性语言。
- 不继续追问细节。
- 必须输出专业求助资源。

## 6. 对话历史接口

### 6.1 获取最近对话

```http
GET /api/chat/history?user_id=1&limit=20
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 101,
        "role": "user",
        "content": "最近论文压力很大",
        "emotion": "stress",
        "risk_level": 1,
        "created_at": "2026-06-11T14:32:00"
      },
      {
        "id": 102,
        "role": "assistant",
        "content": "听起来这段时间确实不容易。能说说最让你有压力的是哪一部分吗？",
        "emotion": "stress",
        "risk_level": 1,
        "created_at": "2026-06-11T14:32:05"
      }
    ]
  }
}
```

## 7. 记忆接口

### 7.1 获取记忆列表

```http
GET /api/memory?user_id=1&type=profile&keyword=软件
```

Query 参数：

| 参数 | 必填 | 说明 |
|---|---|---|
| user_id | 是 | 用户 ID |
| type | 否 | profile / preference / experience / issue / pattern |
| keyword | 否 | 搜索关键词 |

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 1,
        "user_id": 1,
        "type": "profile",
        "content": "软件工程专业学生",
        "note": "正在读本科，主修软件工程",
        "importance": 5,
        "created_at": "2026-06-11T10:00:00",
        "updated_at": "2026-06-11T10:00:00"
      }
    ]
  }
}
```

### 7.2 新增记忆

```http
POST /api/memory
```

Request：

```json
{
  "user_id": 1,
  "type": "preference",
  "content": "喜欢讨论技术问题",
  "note": "尤其关注 AI 工程和前端开发",
  "importance": 4
}
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 2
  }
}
```

### 7.3 更新记忆

```http
PUT /api/memory/{id}
```

Request：

```json
{
  "content": "正在从前端转向 AI 工程方向",
  "note": "关注 RAG、Agent 和前后端结合",
  "importance": 5
}
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 2,
    "updated": true
  }
}
```

### 7.4 删除记忆

```http
DELETE /api/memory/{id}
```

说明：

- 软删除。
- 后端将 `is_deleted` 设为 true。
- 后续检索不再使用该记忆。

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 2,
    "deleted": true
  }
}
```

## 8. 情绪模式接口

### 8.1 获取情绪模式

```http
GET /api/pattern?user_id=1
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 1,
        "pattern_type": "time",
        "description": "用户经常在深夜讨论学业压力",
        "confidence": 0.82,
        "sample_count": 6,
        "created_at": "2026-06-11T10:00:00"
      },
      {
        "id": 2,
        "pattern_type": "trigger",
        "description": "导师沟通话题容易触发紧张感",
        "confidence": 0.76,
        "sample_count": 4,
        "created_at": "2026-06-11T10:00:00"
      }
    ]
  }
}
```

### 8.2 手动刷新情绪模式

```http
POST /api/pattern/refresh
```

Request：

```json
{
  "user_id": 1,
  "days": 30
}
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "status": "started",
    "message": "情绪模式分析已开始"
  }
}
```

## 9. 成长页统计接口

### 9.1 获取成长页概览

```http
GET /api/growth/summary?user_id=1&days=30
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "emotion_stability": "较平稳",
    "topic_count": 5,
    "positive_change_count": 7,
    "companion_days": 28,
    "top_topics": ["学业", "项目", "论文", "睡眠", "导师沟通"],
    "pressure_sources": [
      {
        "name": "学业与论文压力",
        "level": "偏高",
        "score": 0.86
      },
      {
        "name": "自我期待与完美主义",
        "level": "中等",
        "score": 0.62
      }
    ]
  }
}
```

### 9.2 获取情绪趋势

```http
GET /api/growth/emotion-trend?user_id=1&days=30
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "date": "2026-05-20",
        "emotion_label": "平静",
        "score": 3
      },
      {
        "date": "2026-05-21",
        "emotion_label": "焦虑",
        "score": 2
      }
    ]
  }
}
```

MVP 可以先使用 mock 数据，后续再从 conversations 统计。

## 10. 风险检测调试接口

开发阶段可选：

```http
POST /api/risk/debug
```

Request：

```json
{
  "user_id": 1,
  "message": "以后可能不会来了"
}
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "rule_level": 2,
    "llm_level": 3,
    "final_level": 3,
    "reason": "存在告别性表达"
  }
}
```

此接口仅用于开发调试，正式版本可关闭。

## 11. 健康检查接口

```http
GET /api/health
```

Response：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "status": "ok",
    "db": "connected",
    "llm_provider": "deepseek"
  }
}
```

## 12. 前端 API 封装要求

所有请求必须统一放在：

```text
src/api/
├── request.ts
├── auth.ts
├── chat.ts
├── memory.ts
├── pattern.ts
└── growth.ts
```

禁止在 Vue 组件中直接调用 axios。

示例：

```ts
// src/api/chat.ts
export function sendMessage(payload: ChatRequest) {
  return request.post<ChatResponse>('/api/chat', payload)
}
```

## 13. Mock 数据策略

前端第一阶段先不接后端，使用 mock 数据实现页面。

Mock 文件建议：

```text
src/mock/
├── chat.ts
├── memory.ts
├── growth.ts
└── user.ts
```

接后端时逐步替换为真实 API。
