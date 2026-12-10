import "./style.css";

import { createPinia } from "pinia";
import { createApp, watch } from "vue";

import App from "./App.vue";
import { makeRouter } from "./router.js";
import { OLD_STORAGE_KEY, STORAGE_KEY, useEditorStore } from "./stores/editor.js";

const app = createApp(App);
app.use(createPinia());

/** Die Datei, die zuletzt offen war, wie der Browser sie sich gemerkt hat. */
function rememberedFile() {
  try {
    const name = localStorage.getItem(STORAGE_KEY);
    if (name !== null) return name;
    // aus der Zeit, als der Browser sich den ganzen Stand merkte
    return JSON.parse(localStorage.getItem(OLD_STORAGE_KEY))?.serverName || "";
  } catch {
    // nichts gemerkt oder kein Speicher
    return "";
  }
}

const store = useEditorStore();
// der Verlauf für Rückgängig und Wiederholen bemerkt jede Änderung
store.$subscribe(() => store.record());
// gemerkt wird nur, wenn eine andere Datei geladen oder gespeichert wird
watch(
  () => store.serverName,
  (name) => {
    try {
      localStorage.setItem(STORAGE_KEY, name);
    } catch {
      // ohne Speicher geht es auch
    }
  },
);

// Erst die Datei vom Server holen, dann die Seite zeigen: Sonst stünde die
// Adresse einer Karte (/karte/2) kurz auf einem leeren Projekt und würde
// auf die erste Karte berichtigt.
store.start(rememberedFile()).finally(() => {
  app.use(makeRouter());
  app.mount("#app");
});
