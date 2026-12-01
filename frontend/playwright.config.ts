import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 60000,
  use: {
    baseURL: process.env.LAB_UI_URL || 'http://127.0.0.1:8080',
    browserName: 'chromium',
    channel: process.platform === 'win32' ? 'msedge' : undefined,
    timezoneId: process.env.LAB_BROWSER_TIMEZONE || 'UTC',
    viewport: { width: 1440, height: 1000 },
    screenshot: 'only-on-failure',
    trace: 'retain-on-failure',
  },
  outputDir: '../artifacts/browser',
})
