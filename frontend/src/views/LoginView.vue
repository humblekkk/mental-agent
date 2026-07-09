<template>
  <main class="login-page">
    <button class="lang-switch">◎ 简体中文 ⌄</button>

    <!-- 左侧品牌区 -->
    <section class="login-intro">
      <div class="brand-row">
        <div class="login-mark">小</div>
        <div>
          <h1 class="brand-name">小陪</h1>
          <p class="brand-sub">Emotion Companion AI</p>
        </div>
      </div>
      <h2 class="welcome-text">
        欢迎回来，慢慢说，<br />我一直都在。
      </h2>
      <p class="intro-copy">
        在这里，你可以自由表达，<br />被理解、被记住、被支持。
      </p>
      <div class="feature-list">
        <div class="feature-item">
          <span class="feature-icon">▣</span>
          <strong>长期记忆</strong>
          <small>记住你的重要信息与成长</small>
        </div>
        <div class="feature-item">
          <span class="feature-icon">☻</span>
          <strong>情绪陪伴</strong>
          <small>理解你的情绪，给你温暖回应</small>
        </div>
        <div class="feature-item">
          <span class="feature-icon">▥</span>
          <strong>语音互动</strong>
          <small>自然语音交流，随时倾诉</small>
        </div>
      </div>
    </section>

    <!-- 右侧登录卡片 -->
    <section class="auth-card soft-card">
      <div v-if="errorMsg" class="auth-error">{{ errorMsg }}</div>
      <div class="auth-tabs">
        <button :class="{ active: mode === 'login' }" @click="mode = 'login'">登录</button>
        <button :class="{ active: mode === 'register' }" @click="mode = 'register'">注册</button>
      </div>

      <!-- 登录表单 -->
      <form v-if="mode === 'login'" class="auth-form" @submit.prevent="submitLogin">
        <label class="field-label">
          用户名 / 邮箱
          <input v-model="username" type="text" placeholder="请输入用户名或邮箱" />
        </label>
        <label class="field-label">
          密码
          <input v-model="password" type="password" placeholder="请输入密码" />
        </label>
        <div class="form-extra">
          <label class="remember"><input type="checkbox" /> 记住我</label>
          <a class="forgot-link">忘记密码?</a>
        </div>
        <button type="submit" class="soft-button full" :disabled="submitting">{{ submitting ? '登录中...' : '登 录' }}</button>
        <div class="divider"><span>或</span></div>
        <button type="button" class="ghost-button full">微信登录</button>
        <p class="switch-hint">
          还没有账号？<button type="button" class="link-btn" @click="mode = 'register'">立即注册</button>
        </p>
      </form>

      <!-- 注册表单 -->
      <form v-if="mode === 'register'" class="auth-form" @submit.prevent="submitRegister">
        <div v-if="errorMsg" class="auth-error">{{ errorMsg }}</div>
        <label class="field-label">
          昵称
          <input v-model="regNickname" type="text" placeholder="给自己取一个温暖的昵称" />
        </label>
        <label class="field-label">
          用户名 / 邮箱
          <input v-model="regUsername" type="text" placeholder="请输入用户名或邮箱" />
        </label>
        <label class="field-label">
          密码
          <input v-model="regPassword" type="password" placeholder="请设置密码（至少6位）" />
        </label>
        <label class="field-label">
          确认密码
          <input v-model="regConfirm" type="password" placeholder="请再次输入密码" />
        </label>
        <button type="submit" class="soft-button full" :disabled="submitting">{{ submitting ? '注册中...' : '注 册' }}</button>
        <p class="switch-hint">
          已有账号？<button type="button" class="link-btn" @click="mode = 'login'">立即登录</button>
        </p>
      </form>
    </section>

    <footer class="login-footer">
      <strong>我们重视你的隐私与安全</strong>
      <span>所有对话内容仅用于日常情绪支持，不替代专业医疗服务。</span>
      <small>用户协议 &nbsp;|&nbsp; 隐私政策 &nbsp;|&nbsp; 安全说明</small>
    </footer>
  </main>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../stores/userStore'

const router = useRouter()
const userStore = useUserStore()
const mode = ref<'login' | 'register'>('login')
const username = ref('demo@example.com')
const password = ref('demo')
const regNickname = ref('')
const regUsername = ref('')
const regPassword = ref('')
const regConfirm = ref('')
const errorMsg = ref('')
const submitting = ref(false)

async function submitLogin() {
  errorMsg.value = ''
  submitting.value = true
  try {
    await userStore.login(username.value, password.value)
    router.push('/chat')
  } catch (e: any) {
    errorMsg.value = e.message || '登录失败，请检查用户名和密码'
  } finally {
    submitting.value = false
  }
}

async function submitRegister() {
  errorMsg.value = ''
  if (!regNickname.value.trim() || !regUsername.value.trim()) {
    errorMsg.value = '请填写昵称和用户名'
    return
  }
  if (!regPassword.value || regPassword.value.length < 6) {
    errorMsg.value = '密码至少需要6位'
    return
  }
  if (regPassword.value !== regConfirm.value) {
    errorMsg.value = '两次密码输入不一致'
    return
  }
  submitting.value = true
  try {
    await userStore.register(regUsername.value, regPassword.value, regNickname.value)
    router.push('/chat')
  } catch (e: any) {
    errorMsg.value = e.message || '注册失败，请稍后重试'
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.login-page {
  height: 100vh;
  padding: 40px 64px 80px;
  display: grid;
  grid-template-columns: 1fr 420px;
  gap: 64px;
  align-items: center;
  justify-content: center;
  max-width: 1280px;
  margin: 0 auto;
  position: relative;
  overflow: hidden;
}

/* 底部装饰渐变 */
.login-page::after {
  content: '';
  position: absolute;
  inset: auto 0 0;
  height: 160px;
  background: linear-gradient(160deg, rgba(185, 215, 234, 0.55), rgba(244, 229, 212, 0.45));
  clip-path: polygon(0 45%, 20% 65%, 42% 38%, 64% 60%, 84% 32%, 100% 55%, 100% 100%, 0 100%);
  z-index: -1;
  pointer-events: none;
}

/* 语言切换 */
.lang-switch {
  position: absolute;
  top: 28px;
  right: 48px;
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 9px 18px;
  font-size: 14px;
  background: var(--surface);
  color: var(--muted);
  cursor: pointer;
  z-index: 2;
}

/* ===== 左侧品牌区 ===== */
.login-intro {
  max-width: 440px;
}

.brand-row {
  display: flex;
  gap: 16px;
  align-items: center;
  margin-bottom: 48px;
}

.login-mark {
  width: 62px;
  height: 62px;
  display: grid;
  place-items: center;
  color: #fff;
  border-radius: 18px;
  font-weight: 800;
  font-size: 26px;
  background: radial-gradient(circle at 34% 22%, #f2d6c9, #8b7cf6 70%);
  box-shadow: var(--shadow-purple);
  flex-shrink: 0;
}

.brand-name {
  margin: 0;
  font-size: 38px;
  font-weight: 800;
  color: var(--text-heading);
  line-height: 1.1;
}

.brand-sub {
  margin: 4px 0 0;
  color: var(--muted);
  font-size: 14px;
  letter-spacing: 0.5px;
}

.welcome-text {
  margin: 0 0 16px;
  font-size: 30px;
  font-weight: 750;
  line-height: 1.45;
  color: var(--text-heading);
}

.intro-copy {
  font-size: 16px;
  line-height: 1.75;
  color: var(--muted);
  margin: 0;
}

/* 功能列表 */
.feature-list {
  display: grid;
  gap: 12px;
  margin-top: 36px;
}

.feature-item {
  display: grid;
  grid-template-columns: 38px 1fr;
  align-items: center;
  column-gap: 14px;
  padding: 12px 14px;
  border: 1px solid var(--border);
  border-radius: 16px;
  background: var(--surface);
  box-shadow: var(--shadow-sm);
  max-width: 280px;
  transition: border-color 0.15s;
}

.feature-item:hover {
  border-color: rgba(139, 124, 246, 0.3);
}

.feature-icon {
  grid-row: span 2;
  width: 38px;
  height: 38px;
  display: grid;
  place-items: center;
  border-radius: 12px;
  color: #5aa899;
  font-size: 18px;
  background: rgba(190, 229, 211, 0.55);
}

.feature-item strong {
  font-size: 15px;
  color: var(--text-heading);
}

.feature-item small {
  font-size: 13px;
  color: var(--muted);
}

/* ===== 右侧登录卡片 ===== */
.auth-card {
  padding: 36px 38px 32px;
  border-radius: 24px;
  box-shadow: var(--shadow-md);
}

.auth-tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  border-bottom: 1px solid var(--border);
  margin-bottom: 28px;
}

.auth-error {
  background: #fef2f2;
  color: #dc2626;
  border: 1px solid #fecaca;
  border-radius: 10px;
  padding: 10px 14px;
  font-size: 14px;
  margin-bottom: 16px;
}

.auth-tabs button {
  border: 0;
  background: transparent;
  padding: 0 0 14px;
  color: var(--muted);
  font-size: 20px;
  font-weight: 700;
  cursor: pointer;
  transition: color 0.15s;
}

.auth-tabs button.active {
  color: var(--primary-strong);
  box-shadow: inset 0 -3px 0 var(--primary);
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.field-label {
  display: block;
  margin-bottom: 6px;
  font-size: 14px;
  font-weight: 650;
  color: var(--text-heading);
}

.field-label input {
  display: block;
  width: 100%;
  height: 48px;
  margin-top: 8px;
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 0 16px;
  font-size: 15px;
  outline: none;
  background: var(--bg);
  transition: border-color 0.15s, box-shadow 0.15s;
}

.field-label input:focus {
  border-color: var(--primary);
  box-shadow: 0 0 0 3px var(--primary-light);
  background: var(--surface);
}

.form-extra {
  display: flex;
  justify-content: space-between;
  align-items: center;
  color: var(--muted);
  font-size: 14px;
  margin: 10px 0 18px;
}

.remember {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 400;
  cursor: pointer;
}

.remember input {
  accent-color: var(--primary);
}

.forgot-link {
  color: var(--primary-strong);
  cursor: pointer;
  font-size: 14px;
}

.forgot-link:hover {
  text-decoration: underline;
}

.full {
  width: 100%;
  min-height: 50px;
  font-size: 17px;
}

.divider {
  margin: 20px 0 16px;
  text-align: center;
  color: var(--weak);
  font-size: 14px;
  position: relative;
}

.divider::before,
.divider::after {
  content: '';
  position: absolute;
  top: 50%;
  width: 38%;
  height: 1px;
  background: var(--border);
}

.divider::before { left: 0; }
.divider::after { right: 0; }

.divider span {
  background: var(--surface);
  padding: 0 12px;
  position: relative;
  z-index: 1;
}

.switch-hint {
  text-align: center;
  color: var(--muted);
  font-size: 14px;
  margin: 18px 0 0;
}

.link-btn {
  border: 0;
  background: transparent;
  color: var(--primary-strong);
  font-weight: 650;
  cursor: pointer;
  padding: 0;
}

.link-btn:hover {
  text-decoration: underline;
}

/* ===== 底部 ===== */
.login-footer {
  position: absolute;
  left: 0;
  right: 0;
  bottom: 16px;
  display: grid;
  justify-items: center;
  gap: 6px;
  color: var(--weak);
  font-size: 13px;
}

.login-footer strong {
  color: var(--muted);
  font-size: 14px;
}

/* ===== 响应式 ===== */
@media (max-width: 1024px) {
  .login-page {
    grid-template-columns: 1fr;
    padding: 80px 24px 140px;
    gap: 40px;
    overflow-y: auto;
  }

  .login-intro {
    max-width: 100%;
    text-align: center;
  }

  .brand-row {
    justify-content: center;
    margin-bottom: 28px;
  }

  .feature-list {
    justify-items: center;
  }

  .auth-card {
    max-width: 420px;
    margin: 0 auto;
  }
}
</style>
