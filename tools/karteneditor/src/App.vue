<script setup>
import { onBeforeUnmount, onMounted } from "vue";
import { RouterView } from "vue-router";

import AppDialog from "./components/AppDialog.vue";
import StatusBar from "./components/StatusBar.vue";
import TheHeader from "./components/TheHeader.vue";
import { useDialogStore } from "./stores/dialog.js";
import { useEditorStore } from "./stores/editor.js";

const store = useEditorStore();
const dialog = useDialogStore();

/**
 * Strg+Z nimmt zurück, Strg+Umschalt+Z oder Strg+Y stellt wieder her (auf
 * dem Mac mit der Befehlstaste). Steht der Cursor in einem Textfeld, bleibt
 * die Taste beim Browser: Dort nimmt sie das Getippte zurück, wie gewohnt.
 * Solange eine Rückfrage offen ist, gilt die Taste nicht.
 */
function onKey(event) {
  if (!(event.ctrlKey || event.metaKey) || event.altKey || dialog.current) return;
  const key = event.key.toLowerCase();
  if (key !== "z" && key !== "y") return;
  if (event.target.closest?.("input, textarea, select")) return;
  event.preventDefault();
  if (key === "y" || event.shiftKey) store.redo();
  else store.undo();
}

/**
 * Wer die Seite verlässt oder neu lädt, solange etwas ungespeichert ist,
 * bekommt die Rückfrage des Browsers. Der Editor merkt sich den Stand nicht
 * selbst; was nicht auf dem Server gespeichert ist, wäre sonst verloren.
 */
function onLeave(event) {
  if (!store.dirty) return;
  event.preventDefault();
  // ältere Browser fragen nur, wenn hier etwas steht
  event.returnValue = "";
}

/**
 * Kehrt man zum Reiter des Editors zurück, holt er Gegner, Dinge und
 * Raumklassen neu vom Server: Inzwischen kann jemand auf der VM Code
 * geändert und neu geladen haben, etwa eine Raumklasse in raeume.py.
 */
function onVisible() {
  if (document.visibilityState === "visible") store.refreshPrototypes();
}

onMounted(() => {
  window.addEventListener("keydown", onKey);
  window.addEventListener("beforeunload", onLeave);
  document.addEventListener("visibilitychange", onVisible);
});
onBeforeUnmount(() => {
  window.removeEventListener("keydown", onKey);
  window.removeEventListener("beforeunload", onLeave);
  document.removeEventListener("visibilitychange", onVisible);
});
</script>

<template>
  <div class="min-h-screen">
    <TheHeader />
    <StatusBar />
    <RouterView />
    <AppDialog />
  </div>
</template>
