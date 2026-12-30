import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  base: "/static/family/",
  build: {
    outDir: "../app/static/family",
    emptyOutDir: false,
    rollupOptions: {
      output: {
        entryFileNames: "app.js",
        chunkFileNames: "chunk-[name].js",
        assetFileNames: (info) => {
          if (info.name && info.name.endsWith(".css")) return "app.css";
          return "asset-[name][extname]";
        },
      },
    },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:5000",
      "/family": "http://127.0.0.1:5000",
      "/auth": "http://127.0.0.1:5000",
    },
  },
});
