<script setup>
import { watch } from "vue";
import { useRouter } from "vue-router";

import ExportBlocks from "../components/ExportBlocks.vue";
import MapGrid from "../components/MapGrid.vue";
import MapSettings from "../components/MapSettings.vue";
import MapTabs from "../components/MapTabs.vue";
import ProblemList from "../components/ProblemList.vue";
import RoomForm from "../components/RoomForm.vue";
import ToolBar from "../components/ToolBar.vue";
import TransitionForm from "../components/TransitionForm.vue";
import { useEditorStore } from "../stores/editor.js";

/** Die Ansicht einer Karte: links das Gitter, rechts die Felder und Blöcke. */
const props = defineProps({ index: { type: String, required: true } });

const store = useEditorStore();
const router = useRouter();

// Die Adresse bestimmt die gezeigte Karte; gibt es die Nummer nicht, wird
// die Adresse berichtigt.
watch(
  () => [props.index, store.project.maps.length],
  () => {
    store.show(props.index);
    if (String(store.current) !== props.index) router.replace(`/karte/${store.current}`);
  },
  { immediate: true },
);
</script>

<template>
  <main class="flex items-start">
    <div class="min-w-0 flex-1 space-y-2 overflow-auto p-3">
      <MapTabs />
      <MapSettings />
      <ToolBar />
      <MapGrid />
      <ProblemList />
    </div>
    <aside class="w-[440px] shrink-0 border-l border-neutral-300 p-3">
      <RoomForm v-if="store.selectedRoom" :room="store.selectedRoom" />
      <TransitionForm v-else-if="store.selectedTransition" :transition="store.selectedTransition" />
      <section v-else class="panel" data-test="nothing-selected">
        <h2 class="panel-title">Nichts ausgewählt</h2>
        <p class="text-sm">Einen Raum oder Übergang anklicken, um ihn zu bearbeiten.</p>
      </section>
      <ExportBlocks />
    </aside>
  </main>
</template>
