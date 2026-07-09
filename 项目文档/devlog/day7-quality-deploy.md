# Day 7 — 边界情况完善 + 前端测试 + 部署准备

日期: 2026-07-09

## 一、边界情况完善

### 新建通用组件
- `components/common/EmptyState.vue` — 空状态占位 (icon/title/description/actionLabel)
- `components/common/InlineError.vue` — 内联错误提示 (message/retry)

### API 层改进 (`api/request.ts`)
- 添加 `AbortController` 超时 (15s)
- 区分网络错误和 HTTP 错误，网络错误给出中文提示
- 统一 `RequestError` 结构 `{ code, message, isNetworkError }`

### 各视图补齐状态

| 视图 | Loading | Empty | Error |
|------|---------|-------|-------|
| ChatView | LoadingState (已有) | EmptyState (初次进入) | InlineError + retry |
| MemoryView | LoadingState (新增) | EmptyState (无记忆) | InlineError + retry + mock 降级 |
| GrowthView | LoadingState (已有) | EmptyState + 刷新按钮 | InlineError + retry |
| LoginView | 按钮态 (已有) | — | errorMsg (已有) |

### Store 改造
- chatStore: 添加 `error` state，loadHistory/sendMockMessage 设置/清除 error
- memoryStore: 添加 `loading`/`error` state
- patternStore: 添加 `error` state

### 其他修复
- LoginView: 注册表单字段 v-model 绑定完整化 (regNickname/regUsername/regPassword/regConfirm)
- LoginView: 前端表单验证 (昵称非空、密码长度、两次密码一致)
- userStore: 添加 `register()` action，调用 `/api/auth/register`

---

## 二、前端自动化测试

### 依赖
```
vitest + @vue/test-utils + jsdom + @pinia/testing
```

### 配置
- `vitest.config.ts` — jsdom 环境，@ alias
- `src/__tests__/setup.ts` — localStorage mock + beforeEach 清理

### 测试覆盖 (10 test files, 57 tests)

| 文件 | 测试数 | 覆盖内容 |
|------|--------|----------|
| stores/userStore | 7 | login, register, logout, initFromStorage, token 持久化 |
| stores/chatStore | 6 | loadHistory, sendMockMessage(成功/failback), loading, error, 空内容拦截 |
| stores/memoryStore | 9 | filteredMemories getter, loadMemories, saveEditing, removeMemory, error |
| stores/patternStore | 5 | loadPatterns(合并数据), refreshPatterns, error |
| stores/voiceStore | 10 | playSpeech, stopSpeech, toggleAsr/Tts, 状态管理 |
| api/request | 6 | 200, Authorization header, 401 重定向, 500 错误, 网络错误, 超时 |
| components/EmptyState | 3 | 默认/自定义 props, action emit |
| components/InlineError | 4 | 空消息隐藏, 错误显示, retry 按钮, click 回调 |
| components/ChatInput | 5 | 渲染, send emit, 空内容拦截, 两种 placeholder |
| components/ChatMessage | 4 | user/assistant 渲染, 播放按钮显隐 |

**运行**: `npx vitest run` → 10 passed, 57 passed, 0 failed

---

## 三、部署准备

### 新增文件
```
mental-agent/
├── docker-compose.yml          # 3 services: frontend + backend + mysql
├── frontend/
│   ├── Dockerfile              # node:20-alpine → nginx:alpine 多阶段构建
│   └── nginx.conf              # SPA fallback + /api/ 反向代理 + gzip
├── backend/
│   ├── Dockerfile              # python:3.12-slim + uvicorn
│   └── .env.example            # 环境变量模板（移除硬编码 key）
```

### Docker Compose 架构
- `frontend` — nginx 端口 80，SPA fallback，/api → backend:8000
- `backend` — uvicorn 端口 8000，依赖 mysql healthcheck
- `mysql` — 8.0，utf8mb4，volume 持久化

### 启动
```bash
cp backend/.env.example backend/.env  # 编辑 LLM_API_KEY
docker compose up -d
# 访问 http://localhost
```

---

## 验证结果
- ✅ TypeScript 零错误
- ✅ Vite 构建成功 (2.1 MB JS + 397 KB CSS)
- ✅ 57 个 vitest 测试全部通过
- ✅ Docker 配置文件就绪
