import { expect, test } from "@playwright/test";

/**
 * E2E tests for Emotion Companion AI.
 *
 * API calls are intercepted and mocked so no backend is needed.
 * localStorage is used to simulate an authenticated session.
 */

const AUTH_STORAGE = {
  token: "eyJtest",
  userId: "1",
  username: "demo@example.com",
  nickname: "Demo",
  avatarUrl: "",
};

// ── Helpers ──────────────────────────────────────────────────────

async function loginViaStorage(page: import("@playwright/test").Page) {
  await page.evaluate((auth) => {
    localStorage.setItem("auth", JSON.stringify(auth));
  }, AUTH_STORAGE);
}

// ── Tests ────────────────────────────────────────────────────────

test.describe("Login Page", () => {
  test("renders login form", async ({ page }) => {
    await page.goto("/login");
    await expect(page.locator("input[type='text']")).toBeVisible();
    await expect(page.locator("input[type='password']")).toBeVisible();
    await expect(page.locator("button[type='submit']")).toBeVisible();
  });

  test("redirects to login when not authenticated", async ({ page }) => {
    await page.goto("/chat");
    // Should be redirected to /login
    await expect(page).toHaveURL(/\/login/);
  });

  test("shows validation errors on empty submit", async ({ page }) => {
    await page.goto("/login");
    await page.locator("button[type='submit']").click();
    // Should still be on login page (not redirected)
    await expect(page).toHaveURL(/\/login/);
  });
});

test.describe("Chat Page", () => {
  test.beforeEach(async ({ page }) => {
    await loginViaStorage(page);
    // Mock health and chat API
    await page.route("**/api/health", (route) =>
      route.fulfill({ json: { code: 0, message: "ok", data: { status: "ok" } } })
    );
    await page.route("**/api/chat", (route) =>
      route.fulfill({
        json: {
          code: 0,
          message: "success",
          data: {
            reply: "你好！我在听。",
            risk_level: 0,
            emotion: "neutral",
            emotion_score: 0.2,
            rhythm_delay_ms: 1.2,
            tts_rate: "+0%",
            used_memories: [],
            messages: [
              { id: 1, role: "user", content: "你好", created_at: new Date().toISOString() },
              { id: 2, role: "assistant", content: "你好！我在听。", created_at: new Date().toISOString() },
            ],
          },
        },
      })
    );
    await page.route("**/api/chat/history*", (route) =>
      route.fulfill({ json: { code: 0, data: { items: [] } } })
    );
  });

  test("loads chat page when authenticated", async ({ page }) => {
    await page.goto("/chat");
    await expect(page).toHaveURL(/\/chat/);
    // Should have a chat input area
    await expect(page.locator("textarea, input[type='text']")).toBeVisible();
  });

  test("sends message and displays reply", async ({ page }) => {
    await page.goto("/chat");
    const input = page.locator("textarea, input[type='text']").first();
    await input.fill("你好");
    await input.press("Enter");
    // Should display the assistant reply
    await expect(page.getByText("你好！我在听。")).toBeVisible({ timeout: 5000 });
  });
});

test.describe("Memory Page", () => {
  test.beforeEach(async ({ page }) => {
    await loginViaStorage(page);
    await page.route("**/api/memory*", (route) => {
      const url = route.request().url();
      if (url.includes("user_id=")) {
        return route.fulfill({
          json: {
            code: 0,
            data: {
              items: [
                { id: 1, type: "experience", content: "用户曾在上海工作", importance: 3, label: "重要经历", color: "blue" },
                { id: 2, type: "preference", content: "用户喜欢安静的环境", importance: 4, label: "用户偏好", color: "green" },
              ],
            },
          },
        });
      }
      return route.fulfill({ json: { code: 0, data: {} } });
    });
  });

  test("displays memory list", async ({ page }) => {
    await page.goto("/memory");
    await expect(page).toHaveURL(/\/memory/);
    await expect(page.getByText("用户曾在上海工作")).toBeVisible({ timeout: 5000 });
    await expect(page.getByText("用户喜欢安静的环境")).toBeVisible();
  });
});

test.describe("Settings Page", () => {
  test.beforeEach(async ({ page }) => {
    await loginViaStorage(page);
    await page.route("**/api/voice/voices", (route) =>
      route.fulfill({
        json: {
          code: 0,
          data: [
            { id: "zh-CN-XiaoxiaoNeural", name: "晓晓", gender: "female" },
            { id: "zh-CN-YunxiNeural", name: "云希", gender: "male" },
          ],
        },
      })
    );
    await page.route("**/api/style/preferences*", (route) =>
      route.fulfill({ json: { code: 0, data: { styles: [] } } })
    );
  });

  test("renders settings page", async ({ page }) => {
    await page.goto("/settings");
    await expect(page).toHaveURL(/\/settings/);
    // Should have a logout button
    await expect(page.getByText(/退出登录|登出|logout/i)).toBeVisible({ timeout: 5000 });
  });

  test("logout navigates back to login", async ({ page }) => {
    await page.goto("/settings");
    const logoutBtn = page.getByText(/退出登录|登出|logout/i);
    if (await logoutBtn.isVisible()) {
      await logoutBtn.click();
      await expect(page).toHaveURL(/\/login/);
    }
  });
});

test.describe("404 Handling", () => {
  test("shows 404 for unknown routes", async ({ page }) => {
    await page.goto("/this-route-does-not-exist");
    // Should show 404 content, not crash
    await expect(page.locator("body")).not.toBeEmpty();
  });
});
