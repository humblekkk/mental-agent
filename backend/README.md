# 小陪 Emotion Companion AI 后端

Phase 2 后端工程骨架：FastAPI + SQLAlchemy + MySQL 8.0 + Alembic。

当前阶段只提供工程骨架、5 张表的模型/迁移和 `/api/health`。不包含 chat、memory、auth、LLM 等业务 API。

## 环境准备

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

复制环境变量示例：

```bash
copy .env.example .env
```

修改 `.env` 中的 MySQL 连接：

```env
DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/emotion_companion?charset=utf8mb4
APP_ENV=development
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

## MySQL 初始化

先在 MySQL 中创建数据库：

```sql
CREATE DATABASE IF NOT EXISTS emotion_companion
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;
```

本项目 MVP 阶段使用 MySQL 8.0，不使用 SQLite、pgvector、Redis、Celery 或向量数据库。

## 数据库迁移

```bash
alembic upgrade head
```

回滚一个版本：

```bash
alembic downgrade -1
```

迁移会创建：

- `users`
- `conversations`
- `memories`
- `emotion_patterns`
- `style_logs`

## 种子数据

迁移完成后可插入演示用户和示例记忆：

```bash
python seed.py
```

演示数据为合成数据，不包含真实用户隐私。

## 启动服务

```bash
uvicorn app.main:app --reload
```

健康检查：

```http
GET http://127.0.0.1:8000/api/health
```

数据库连接正常时返回：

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

## Phase 2 边界

- 不实现业务 API。
- 不接入 LLM。
- 不在代码中硬编码真实密码或 API Key。
- 不修改前端工程。
