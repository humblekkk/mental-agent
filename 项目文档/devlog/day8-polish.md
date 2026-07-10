# Day 8 — style_logs 去模板化 + 语音节奏动态化 + 记忆时间衰减

## 1. style_logs 去模板化落地

### 后端
- 新建 `routers/style.py` — GET `/api/style/preferences` 暴露用户风格偏好
- `style_service.py` 新增：
  - `get_user_styles_detailed()` — 返回完整风格信息（category/phrase/count/strength）
  - `build_style_context()` — 构建自然语言风格上下文，替代原来的简单分号拼接
- `main.py` 注册 style_router
- `chat_service.py` 改进：风格注入改用 `build_style_context()`，生成更温暖的引导段落

### 前端
- 新建 `api/style.ts` — StylePreference 类型 + `getStylePreferences()` API
- `SettingsView.vue` 新增"回复风格偏好"卡片：
  - 加载用户 top-5 风格特征
  - 显示 category、phrase、count、strength
  - 无风格时显示引导文案

## 2. 语音节奏动态化

### 后端
- `chat_service.py` 升级：
  - `_compute_rhythm_delay()` → 多因子动态计算：emotion_type × 情绪强度 × 消息长度 × 夜间模式
  - 新增 `_compute_tts_rate()` — 根据情绪/风险/时间返回 TTS 语速字符串
  - `create_chat_turn()` 返回 `tts_rate` 字段
- `voice_service.py` — `synthesize_speech()` 新增 `rate` 参数，通过 SSML `<prosody rate="...">` 控制语速
- `voice.py` router 传递 `rate` 参数

### 前端
- `api/chat.ts` — ChatResponse 新增 `tts_rate` 字段
- `chatStore.ts` — 新增 `ttsRate` state
- `api/voice.ts` — TTSRequest 新增 `rate` 参数，fetchTTSAudio 传递 rate
- `voiceStore.ts` 重写：
  - `playSpeech()` 新增 `delayMs` 和 `rate` 参数
  - 播放前 await rhythm delay（由 emotion/长度/夜间综合计算）
  - 从 chatStore 获取默认 delay 和 rate
  - stopSpeech 清理 delay timer
- `ChatMessage.vue` — 播放按钮调用 `handlePlay()`，传入动态 delay 和 rate

## 3. 记忆时间衰减模型升级

### Ebbinghaus 指数衰减
- `memory_service.py` 升级：
  - `_time_decay()` 从线性衰减 → **Ebbinghaus 遗忘曲线**：`R = e^(-days / (importance × 30))`
  - importance=1: half-life ≈ 21天
  - importance=3: half-life ≈ 62天  
  - importance=5: half-life ≈ 104天
  - 最低保留 5%（记忆永不彻底消失）
  - 优先使用 `last_accessed_at` 计算（频繁检索的记忆保持新鲜）

### last_accessed_at 跟踪
- `models/memory.py` — 新增 `last_accessed_at` 列
- Alembic migration `0afae20fdf81` — add_last_accessed_at_to_memories
- `retrieve_relevant_memories()` — 检索到的记忆自动标记访问时间
- `save_extracted_memories()` — 新记忆初始化 last_accessed_at；去重命中时更新
- 新增 `_mark_memory_accessed()` 辅助函数

### 设计效果
- 被频繁检索的记忆 → last_accessed_at 持续更新 → 衰减重置 → 保持高分
- 长期未被提及的记忆 → 自然衰减 → 降低检索权重
- 重要性影响衰减速率：重要记忆衰退更慢

## 验证结果
- TypeScript 零错误
- 57/57 Vitest 全部通过
- Alembic migration 已执行
- 后端 imports 验证通过
