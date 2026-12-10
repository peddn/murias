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
  else store.markSaved();
} catch {
  // nichts gemerkt oder kein Speicher: leer anfangen
  store.markSaved();
}
store.record();
// der Verlauf für Rückgängig und Wiederholen bemerkt jede Änderung
store.$subscribe(() => store.record());
store.refreshFiles();
store.$subscribe((_mutation, state) => {
  try {
    const { project, filename, serverName, savedText } = state;
    localStorage.setItem(STORAGE_KEY, JSON.stringify({ project, filename, serverName, savedText }));
  } catch {
    // ohne Speicher geht es auch
  }
});

app.use(makeRouter());
app.mount("#app");
