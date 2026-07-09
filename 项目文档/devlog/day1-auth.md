# Day 1 改动记录 — Auth 安全修复 + JWT 中间件

> 日期：2026-07-07  
> 关联计划：`C:\Users\21177\.claude\plans\functional-enchanting-puppy.md`

---

## 改动概览

| # | 文件 | 操作 | 说明 |
|---|------|------|------|
| 1 | `backend/requirements.txt` | 修改 | 添加 `python-jose`, `passlib[bcrypt]`, `bcrypt` |
| 2 | `backend/app/core/config.py` | 修改 | 新增 `jwt_secret_key`, `jwt_algorithm`, `jwt_expire_minutes` |
| 3 | `backend/app/schemas/auth.py` | 修改 | 新增 `UserResponse`, `TokenResponse` schema |
| 4 | `backend/app/services/auth_service.py` | 重写 | SHA-256 → bcrypt；假 token → JWT；删除 demo 后门 |
| 5 | `backend/app/core/deps.py` | **新建** | `get_current_user` JWT 校验依赖注入 |
| 6 | `backend/seed.py` | 修改 | demo 用户密码改用 bcrypt 哈希；已存在用户也更新 hash |
| 7 | `frontend/src/api/request.ts` | 修改 | 自动附加 `Authorization: Bearer` header；401 自动跳转登录页 |
| 8 | `frontend/src/stores/userStore.ts` | 重写 | 移除 mock 初始数据；token 持久化到 localStorage；新增 `logout`/`initFromStorage` |
| 9 | `frontend/src/router/index.ts` | 修改 | 新增 `beforeEach` auth guard；新增 404 路由 |
| 10 | `frontend/src/views/NotFoundView.vue` | **新建** | 404 页面 |
| 11 | `frontend/src/views/LoginView.vue` | 修改 | 新增错误提示 + submitting 状态 |

---

## 详细变更

### 1. 密码安全：SHA-256 → bcrypt

**之前:**
```python
# auth_service.py (旧)
import hashlib
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def verify_password(password: str, password_hash: str) -> bool:
    known_demo_hashes = {"demo_hash_placeholder", "demo_hash"}  # 后门!
    if password_hash in known_demo_hashes:
        return True
    return secrets.compare_digest(hash_password(password), password_hash)
```

**之后:**
```python
# auth_service.py (新)
from passlib.context import CryptContext
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(password: str, password_hash: str) -> bool:
    return pwd_context.verify(password, password_hash)
```

### 2. Token：假 token → JWT

**之前:** `token: f"phase3-dev-token-{user.id}"` — 无任何安全校验

**之后:** JWT 签名 token，含 `sub` (user_id) + `exp` (过期时间)，默认 7 天有效期

### 3. Auth 中间件 (新建 `deps.py`)

```python
def get_current_user(credentials, db) -> User:
    # 从 Authorization: Bearer <token> 提取 JWT
    # 解码 → 查 DB → 返回 User / 401
```

其他受保护路由可用 `user: User = Depends(get_current_user)` 获取当前用户。

### 4. 前端 Token 持久化

- 登录成功 → `localStorage.setItem('token', ...)` + `localStorage.setItem('user', ...)`
- 每次请求自动从 localStorage 读取 token 附加到 Authorization header
- 401 响应 → 清除 token 并重定向到 `/login`
- 路由守卫 `beforeEach` — 未登录用户访问受保护页 → 跳转 `/login`

### 5. LoginView 增强

- 新增错误提示条（红色）
- 登录按钮 loading 状态（"登录中..."）
- 移除了 `catch` 中的静默 mock fallback

---

## 验收结果

| 检查项 | 状态 |
|--------|------|
| bcrypt 密码哈希 + 验证 | ✅ 通过 |
| JWT token 生成 + 解码 | ✅ 通过 |
| 注册 → 返回 JWT token | ✅ 通过 |
| 登录 → 返回 JWT token | ✅ 通过 |
| demo@example.com / demo 可登录 | ✅ 通过 |
| 错误密码 → 401 | ✅ 通过 |
| 前端 TypeScript 编译 | ✅ 零错误 |
| 未登录访问 /chat → 跳转 /login | ⬜ 待浏览器实测 |
| 404 页面正常显示 | ⬜ 待浏览器实测 |
| token 持久化 | ⬜ 待浏览器实测 |

---

## 下一步

Day 2: LLM 统一客户端 + 主对话接入 (`llm_service.py` + `chat_service.py` 重写)
