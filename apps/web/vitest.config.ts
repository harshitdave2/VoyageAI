import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import { resolve } from "path";

export default defineConfig({
  plugins: [react()],
  test: {
    maxWorkers: 2,
    testTimeout: 15000,
    // Use jsdom to simulate a browser environment.
    environment: "jsdom",
    // Make describe/it/expect available globally without imports.
    globals: true,
    // Run this file before each test file to set up DOM matchers.
    setupFiles: ["./tests/setup.ts"],
    // Exclude Next.js build output and node_modules.
    exclude: ["node_modules", ".next"],
    coverage: {
      provider: "v8",
      reporter: ["text", "json", "html"],
      exclude: ["node_modules/", ".next/", "tests/", "**/*.config.*"],
    },
  },
  resolve: {
    // Mirror the @ alias from tsconfig.json so test imports work identically
    // to app imports.
    alias: {
      "@": resolve(__dirname, "."),
    },
  },
});
