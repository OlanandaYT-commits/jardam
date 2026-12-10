import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "");
  return {
    plugins: [react()],
    server: {
      port: 5173,
      // Запросы /api/... уходят на Django: без CORS и без настроек на бэкенде
      proxy: {
        "/api": env.VITE_PROXY_TARGET || "http://127.0.0.1:8001",
      },
    },
  };
});
