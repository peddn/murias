<script setup>
import { onBeforeUnmount, onMounted } from "vue";
import { RouterView } from "vue-router";

import TheHeader from "./components/TheHeader.vue";
import { useEditorStore } from "./stores/editor.js";

const store = useEditorStore();

/**
 * Strg+Z nimmt zurück, Strg+Umschalt+Z oder Strg+Y stellt wieder her (auf
 * dem Mac mit der Befehlstaste). Steht der Cursor in einem Textfeld, bleibt
 * die Taste beim Browser: Dort nimmt sie das Getippte zurück, wie gewohnt.
 */
function onKey(event) {
  if (!(event.ctrlKey || event.metaKey) || event.altKey) return;
  const key = event.key.toLowerCase();
  if (key !== "z" && key !== "y") return;
  if (event.target.closest?.("input, textarea, select")) return;
  event.preventDefault();
  if (key === "y" || event.shiftKey) store.redo();
  else store.undo();
}

onMounted(() => window.addEventListener("keydown", onKey));
onBeforeUnmount(() => window.removeEventListener("keydown", onKey));
</script>

<template>
  <div class="min-h-screen bg-white text-neutral-900">
    <TheHeader />
    <RouterView />
  </div>
</template>
