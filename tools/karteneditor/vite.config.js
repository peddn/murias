import tailwindcss from "@tailwindcss/vite";
import vue from "@vitejs/plugin-vue";
import { defineConfig } from "vite";

// Der Editor wird von der Webseite des Spiels unter /karteneditor/ ausgeliefert
// (web/website/views/karteneditor.py); dort liegen auch seine gebauten Dateien.
export default defineConfig({
  base: "/karteneditor/",
  plugins: [vue(), tailwindcss()],
  test: {
    environment: "jsdom",
  },
});
