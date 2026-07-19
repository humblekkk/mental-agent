export interface ApiResponse<T> {
  code: number
  message: string
  data: T
}

export interface RequestError {
  code: number
  message: string
  isNetworkError: boolean
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://127.0.0.1:8000'
const DEFAULT_TIMEOUT_MS = 15_000

export interface RequestOptions extends RequestInit {
  timeoutMs?: number
}

function getToken(): string | null {
  return localStorage.getItem('token')
}

/** Throw a structured RequestError so callers can handle network vs HTTP failures distinctly. */
async function throwStructuredError(response: Response, fallbackMsg: string): Promise<never> {
  let body = ''
  try {
    body = await response.text()
  } catch {
    // ignore read failures
  }
  const msg = body || fallbackMsg
  const error: RequestError = {
    code: response.status,
    message: msg,
    isNetworkError: false,
  }
  throw error
}

export async function request<T>(path: string, init?: RequestOptions): Promise<ApiResponse<T>> {
  const url = path.startsWith('http') ? path : `${API_BASE_URL}${path}`
  const token = getToken()
  const { timeoutMs = DEFAULT_TIMEOUT_MS, ...fetchInit } = init ?? {}

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(fetchInit.headers as Record<string, string> | undefined ?? {}),
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  // Abort on timeout
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs)

  let response: Response
  try {
    response = await fetch(url, {
      ...fetchInit,
      headers,
      signal: controller.signal,
    })
  } catch (err: any) {
    clearTimeout(timeoutId)
    // Distinguish network errors (including timeout) from other throws
    if (err?.name === 'AbortError') {
      const error: RequestError = {
        code: 0,
        message: '请求超时，请检查网络后重试',
        isNetworkError: true,
      }
      throw error
    }
    const error: RequestError = {
      code: 0,
      message: '网络连接失败，请确认后端服务已启动',
      isNetworkError: true,
    }
    throw error
  }
  clearTimeout(timeoutId)

  if (response.status === 401) {
    localStorage.removeItem('token')
    localStorage.removeItem('user')
    window.location.href = '/login'
    const error: RequestError = {
      code: 401,
      message: '登录已过期，请重新登录',
      isNetworkError: false,
    }
    throw error
  }

  if (!response.ok) {
    await throwStructuredError(response, `请求失败 (${response.status})`)
  }

  return response.json() as Promise<ApiResponse<T>>
}
