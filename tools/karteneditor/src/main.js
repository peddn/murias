import "./style.css";

import { createPinia } from "pinia";
import { createApp } from "vue";

import App from "./App.vue";
import { makeRouter } from "./router.js";
import { STORAGE_KEY, useEditorStore } from "./stores/editor.js";

const app = createApp(App);
app.use(createPinia());

// Der Browser merkt sich den Stand als Sicherheitsnetz; die gespeicherte
// JSON-Datei bleibt die Quelle.
const store = useEditorStore();
try {
  const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
  if (saved) store.restore(saved);
} catch {
  // nichts gemerkt oder kein Speicher: leer anfangen
}
store.$subscribe((_mutation, state) => {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ project: state.project, filename: state.filename }));
  } catch {
    // ohne Speicher geht es auch
  }
});

app.use(makeRouter());
app.mount("#app");
