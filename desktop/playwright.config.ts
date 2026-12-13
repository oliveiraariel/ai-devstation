import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "./tests",
  workers: 1,
  timeout: 120000,
  use: {
    launchOptions: { executablePath: process.env.CHROMIUM_PATH },
    locale: "pt-BR",
  },
});
