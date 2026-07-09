# Day 6 — 语音输入/输出集成（ASR + TTS）

**日期:** 2026-07-09
**状态:** ✅ 完成

## 背景

小陪的核心体验是"情感陪伴"，纯文字聊天的陪伴感不够强。Day 6 添加语音能力：
- **ASR（语音识别）**：用户在浏览器点击麦克风说话，语音自动转为文字发送
- **TTS（语音合成）**：AI 回复带播放按钮，用户可点击听取语音

## 技术选型

| 模块 | 技术 | 原因 |
|------|------|------|
| 后端 TTS | Edge TTS (`edge-tts==7.2.8`) | 免费、中文语音质量好、无需 API Key |
| 前端 ASR | 浏览器 Web Speech API | Chrome/Edge 原生支持中文、无需服务端、零延迟 |

## 实现详情

### 后端 TTS

**`services/voice_service.py`** (新建):
- `synthesize_speech(text, voice)` — 异步合成 MP3，纯内存操作（BytesIO）
- `list_voices()` — 返回 4 种中文语音（晓晓/云希/晓伊/云扬）
- 错误处理：未知语音自动降级为默认 XiaoXiao

**`routers/voice.py`** (新建):
- `GET /api/voice/voices` — 获取可用语音列表
- `POST /api/voice/tts` — 合成语音，返回 `audio/mpeg` 二进制流

**踩坑：** `edge-tts==6.1.14` 返回 403，升级到 `7.2.8` 解决。

### 前端 ASR

**`composables/useSpeechRecognition.ts`** (新建):
- 封装浏览器 `SpeechRecognition` API
- 支持实时转写（`interimResults: true`）
- 语言：`zh-CN`
- 错误处理：`no-speech` → "未检测到语音"，`not-allowed` → 提示权限
- 浏览器不支持时返回 `isSupported: false`

**`VoiceButton.vue`** (改造):
- 三种状态：idle (紫色🎙) / listening (红色🔴+脉冲圈) / disabled (灰色)
- 录音时红色脉冲动画（`@keyframes mic-pulse`）

**`ChatInput.vue`** (改造):
- 集成 `useSpeechRecognition` composable
- 语音识别的文字实时填入 textarea
- 录音结束后等待 600ms → 自动发送
- ASR 错误显示在 textarea 下方
- 通过 `asrEnabled` 控制 VoiceButton 显示/隐藏

### 前端 TTS 播放

**`api/voice.ts`** (新建):
- `fetchTTSAudio(text, voice)` → 返回 Blob URL
- 绕过 `request()` 包装（二进制响应非 JSON）

**`voiceStore.ts`** (重写):
- Options Store → Setup Store（`defineStore('voice', () => {...})`）
- 新增 `asrEnabled` 状态（修复 SettingsView bug）
- `playSpeech(text, messageId)` — 创建 Audio 播放，结束后自动释放 Blob URL
- `stopSpeech()` — 停止当前播放
- `isPlaying` + `playingMessageId` — 追踪播放状态

**`ChatMessage.vue`** (改造):
- assistant 消息气泡旁新增播放按钮 (🔊/⏸)
- 播放中显示金色脉冲动画
- 点击切换播放/停止
- 通过 `ttsEnabled` 控制按钮显示/隐藏

### 修复 Bug

**SettingsView.vue**: 两个语音 checkbox 都绑定到 `voiceStore.ttsEnabled` → 分别绑定 `voiceStore.asrEnabled` 和 `voiceStore.ttsEnabled`

## 改动文件

| 文件 | 操作 | 说明 |
|------|------|------|
| `backend/requirements.txt` | 修改 | +edge-tts==7.2.8 |
| `backend/app/services/voice_service.py` | 新建 | TTS 合成 + 语音列表 |
| `backend/app/routers/voice.py` | 新建 | 2 个 API 端点 |
| `backend/app/schemas/chat.py` | 修改 | +TTSRequest schema |
| `backend/app/main.py` | 修改 | 注册 voice router |
| `frontend/src/api/voice.ts` | 新建 | TTS API 封装 |
| `frontend/src/composables/useSpeechRecognition.ts` | 新建 | 浏览器 ASR |
| `frontend/src/stores/voiceStore.ts` | 重写 | Setup Store + 真实 actions |
| `frontend/src/components/chat/VoiceButton.vue` | 改造 | 3 态 + 脉冲动画 |
| `frontend/src/components/chat/ChatInput.vue` | 改造 | 集成 ASR 流程 |
| `frontend/src/components/chat/ChatMessage.vue` | 改造 | +播放按钮 |
| `frontend/src/stores/chatStore.ts` | 修改 | sendMockMessage 接受 voiceInput |
| `frontend/src/views/ChatView.vue` | 简化 | 移除 voice prop drilling |
| `frontend/src/views/SettingsView.vue` | 修复 | checkbox 绑定 |

## 验证

```
TypeScript:  0 errors
Vite build:  ✅ (10.89s)
TTS API:     200 OK, 13104 bytes MP3
Voices API:  4 voices returned
ASR:         浏览器语音识别需在 Chrome/Edge 中手动测试
```
