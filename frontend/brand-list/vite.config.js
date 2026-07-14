import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
  build: {
    outDir: path.resolve(__dirname, "../dist"),
    emptyOutDir: true,
    cssCodeSplit: false,
    rollupOptions: {
      output: {
        entryFileNames: "brand-list.js",
        chunkFileNames: "brand-list-[name].js",
        assetFileNames: (asset) =>
          asset.name && asset.name.endsWith(".css")
            ? "brand-list.css"
            : "assets/[name][extname]",
      },
    },
  },
});
