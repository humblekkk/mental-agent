# Phase 2 后端工程骨架 — 开发任务单

## 1. 当前状态

Phase 1 已完成：Vue3 前端 5 个页面全部实现，使用 mock 数据运行，组件拆分和 Pinia 状态管理已就绪。

前端启动方式：
```bash
cd frontend
npm install
npm run dev        # → http://127.0.0.1:5173
```

## 2. Phase 2 目标

创建 FastAPI + MySQL 8.0 后端工程，跑通数据库连接和 Alembic 迁移，输出一个可调用的 `/api/health` 端点。

**不需要实现任何业务逻辑**，不需要接 LLM，不需要写 chat/memory API。只做骨架。

## 3. 技术栈约束

```
FastAPI
SQLAlchemy (ORM)
Pydantic v2    (数据校验)
Alembic        (数据库迁移)
PyMySQL        (MySQL 驱动)
```

绝对禁止：
- 不使用 SQLite
- 不安装 pgvector / chromadb / faiss 等向量库
- 不在 MVP 阶段引入 Redis / Celery / Docker

## 4. 目录结构

```
backend/
├── app/
│   ├── main.py              # FastAPI 入口，CORS，注册路由
│   ├── core/
│   │   ├── config.py        # pydantic-settings，读取 .env
│   │   └── database.py      # SQLAlchemy engine + session
│   ├── models/
│   │   ├── __init__.py      # 导入所有模型，供 Alembic 发现
│   │   ├── user.py
│   │   ├── conversation.py
│   │   ├── memory.py
│   │   ├── emotion_pattern.py
│   │   └── style_log.py
│   ├── schemas/             # Pydantic 请求/响应模型（Phase 3 才用，先留空文件）
│   ├── routers/             # API 路由（Phase 3 才用，先只放 health）
│   │   └── health.py
│   └── services/            # 业务逻辑（Phase 4+ 才用，先留空）
├── alembic/                 # `alembic init alembic` 生成
├── alembic.ini
├── requirements.txt
├── .env.example
└── README.md
```

## 5. 5 张数据表

### 5.1 users

| 字段 | 类型 | 约束 |
|---|---|---|
| id | BIGINT | PK, AUTO_INCREMENT |
| username | VARCHAR(64) | NOT NULL, UNIQUE |
| password_hash | VARCHAR(255) | NOT NULL |
| nickname | VARCHAR(64) | nullable |
| avatar_url | VARCHAR(512) | nullable |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP |
| updated_at | DATETIME | ON UPDATE CURRENT_TIMESTAMP |

索引：`idx_username (username)`

### 5.2 conversations

| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT | PK |
| user_id | BIGINT | NOT NULL |
| role | ENUM('user','assistant','system') | NOT NULL |
| content | TEXT | NOT NULL |
| emotion | VARCHAR(32) | nullable, 情绪分类 |
| emotion_score | FLOAT | DEFAULT 0 |
| risk_level | TINYINT | DEFAULT 0, 范围 0-3 |
| risk_reason | VARCHAR(255) | nullable |
| voice_input | BOOLEAN | DEFAULT FALSE |
| hour_of_day | TINYINT | nullable, 0-23 |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP |

索引：`(user_id, created_at)`, `(user_id, risk_level)`, `(user_id, hour_of_day)`, `(user_id, emotion)`

### 5.3 memories

| 字段 | 类型 | 说明 |
|---|---|---|
| id | BIGINT | PK |
| user_id | BIGINT | NOT NULL |
| type | ENUM('profile','preference','experience','issue','pattern') | NOT NULL |
| content | VARCHAR(512) | NOT NULL |
| note | VARCHAR(1024) | nullable |
| importance | TINYINT | DEFAULT 1, 1-5 |
| source_conversation_id | BIGINT | nullable |
| is_deleted | BOOLEAN | DEFAULT FALSE, 软删除 |
| created_at | DATETIME | DEFAULT CURRENT_TIMESTAMP |
| updated_at | DATETIME | ON UPDATE CURRENT_TIMESTAMP |

索引：`(user_id, type)`, `(user_id, is_deleted)`, `(user_id, importance)`, FULLTEXT `(content)`

### 5.4 emotion_patterns

| 字段 | 类型 |
|---|---|
| id | BIGINT PK |
| user_id | BIGINT NOT NULL |
| pattern_type | ENUM('time','topic','trigger','positive') NOT NULL |
| description | VARCHAR(512) NOT NULL |
| confidence | FLOAT DEFAULT 0 |
| sample_count | INT DEFAULT 0 |
| start_date | DATE nullable |
| end_date | DATE nullable |
| created_at | DATETIME |
| updated_at | DATETIME |

索引：`(user_id, pattern_type)`, `(user_id, confidence)`

### 5.5 style_logs

| 字段 | 类型 |
|---|---|
| id | BIGINT PK |
| user_id | BIGINT NOT NULL |
| phrase | VARCHAR(128) NOT NULL |
| created_at | DATETIME |

索引：`(user_id, created_at)`

## 6. 关键实现细节

### 6.1 config.py

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str = "mysql+pymysql://root:password@localhost:3306/emotion_companion?charset=utf8mb4"
    app_env: str = "development"
    cors_origins: list[str] = ["http://localhost:5173"]
    # LLM 相关 Phase 4 再加

    class Config:
        env_file = ".env"

settings = Settings()
```

### 6.2 database.py

- 使用 `create_engine(settings.database_url, pool_pre_ping=True)`
- `sessionmaker` 创建 `SessionLocal`
- 提供 `get_db()` 依赖注入函数
- 字符集必须 utf8mb4

### 6.3 模型公共基类

```python
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass
```

- 表名用复数：`__tablename__ = "users"` 等
- 字段名 snake_case
- 不使用外键约束（MVP 阶段避免迁移复杂度），但 user_id 逻辑关联
- Enum 字段可以用 SQLAlchemy `Enum` 类型或 `String`，推荐先用 String 简化

### 6.4 main.py

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Emotion Companion AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(health_router, prefix="/api")
```

### 6.5 /api/health 端点

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "status": "ok",
    "db": "connected",
    "llm_provider": null
  }
}
```

需要实际执行 `SELECT 1` 验证数据库连通性。

## 7. Alembic 配置

```bash
cd backend
pip install alembic
alembic init alembic
```

修改 `alembic.ini` 中的 `sqlalchemy.url`，指向 MySQL。

修改 `alembic/env.py`，导入 Base 和所有 models 的 metadata：
```python
from app.models import Base
target_metadata = Base.metadata
```

生成迁移：
```bash
alembic revision --autogenerate -m "init tables"
alembic upgrade head
```

## 8. 初始化种子数据

提供一个独立脚本 `backend/seed.py`（或写在 README 里），插入测试用户和示例记忆：

```sql
INSERT INTO users (username, password_hash, nickname)
VALUES ('demo@example.com', 'demo_hash_placeholder', 'Kai');

INSERT INTO memories (user_id, type, content, importance) VALUES
(1, 'profile', '软件工程专业学生', 5),
(1, 'preference', '喜欢讨论技术问题', 4),
(1, 'issue', '长期面临项目压力', 5),
(1, 'experience', '曾参加 AI 竞赛，当时情绪焦虑', 3),
(1, 'pattern', '经常在深夜讨论学业压力', 4);
```

## 9. .env.example

```env
DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/emotion_companion?charset=utf8mb4
APP_ENV=development
CORS_ORIGINS=http://localhost:5173
```

## 10. 验收标准

- [ ] `cd backend && uvicorn app.main:app --reload` 正常启动
- [ ] `GET /api/health` 返回 `{"status": "ok", "db": "connected"}`
- [ ] MySQL 中存在 5 张表，结构符合上述定义
- [ ] Alembic `upgrade head` 和 `downgrade -1` 均可正常执行
- [ ] 种子数据可查询
- [ ] 代码中无硬编码密码 / API Key
- [ ] 前端项目不受影响，依然能独立运行

## 11. 不需要做的事

- 不实现任何 chat / memory / auth 业务 API
- 不接入 LLM
- 不写前端相关代码
- 不修改 `frontend/` 目录
- 不添加 Redis / Celery / Docker / Nginx
