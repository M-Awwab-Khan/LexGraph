import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./e2e",
  use: {
    baseURL: "http://127.0.0.1:3000",
    channel: process.env.LEXGRAPH_BROWSER_CHANNEL || "chrome",
  },
  workers: 1,
  webServer: [
    {
      command: ".venv/bin/python -m tests.serve_web_fixture",
      cwd: "..",
      url: "http://127.0.0.1:18000/health",
      reuseExistingServer: false,
    },
    {
      command: "npm run start",
      url: "http://127.0.0.1:3000",
      env: { LEXGRAPH_API_URL: "http://127.0.0.1:18000" },
      reuseExistingServer: false,
    },
  ],
});
