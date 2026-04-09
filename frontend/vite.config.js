import { fileURLToPath, URL } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      "@segment/analytics-next": fileURLToPath(
        new URL("./src/vendor/segment-analytics-next-stub.js", import.meta.url)
      )
    }
  },
  optimizeDeps: {
    exclude: [
      "@neo4j-nvl/base",
      "@neo4j-nvl/layout-workers",
      "@segment/analytics-next"
    ]
  }
});
