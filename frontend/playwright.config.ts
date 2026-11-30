import { defineConfig } from "@playwright/test";
import path from "node:path";

const backendDir = path.resolve(__dirname, "../backend");
const e2eDbPath = path.resolve(backendDir, ".e2e_test.db");

export default defineConfig({
  testDir: "./tests/e2e",
  timeout: 60_000,
  retries: 0,
  use: {
    baseURL: "http://127.0.0.1:3000",
    headless: true,
  },
  webServer: [
    {
      command: `bash -lc "cd '${backendDir}' && E2E_DB_PATH='${e2eDbPath}' .venv/bin/python tests/e2e_seed.py && APP_ENV=test AI_PROVIDER=mock SECRET_KEY='e2e-test-secret-key-at-least-32-chars' CORS_ORIGINS='http://127.0.0.1:3000,http://localhost:3000' DATABASE_URL='sqlite+pysqlite:///${e2eDbPath}' .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000"`,
      url: "http://127.0.0.1:8000/api/v1/health/ready",
      reuseExistingServer: false,
      timeout: 30_000,
    },
    {
      command:
        "bash -lc \"mkdir -p .next/standalone/.next && cp -r .next/static .next/standalone/.next/ && cp -r public .next/standalone/ && PORT=3000 HOSTNAME=127.0.0.1 NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000 node .next/standalone/server.js\"",
      url: "http://127.0.0.1:3000/api/health",
      reuseExistingServer: false,
      timeout: 30_000,
    },
  ],
});
