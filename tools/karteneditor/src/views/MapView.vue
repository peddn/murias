<script setup>
import { computed, watch } from "vue";
import { useRouter } from "vue-router";

import MapGrid from "../components/MapGrid.vue";
import MapSettings from "../components/MapSettings.vue";
import MapTabs from "../components/MapTabs.vue";
import ProblemList from "../components/ProblemList.vue";
import ColorLegend from "../components/ColorLegend.vue";
import RoomForm from "../components/RoomForm.vue";
import StockList from "../components/StockList.vue";
import TemplateForm from "../components/TemplateForm.vue";
import TemplateList from "../components/TemplateList.vue";
import ToolBar from "../components/ToolBar.vue";
import TransitionForm from "../components/TransitionForm.vue";
import { useEditorStore } from "../stores/editor.js";

/**
 * Die Ansicht einer Karte: links Reiter, Werkzeuge, Gitter und Hinweise,
 * rechts was gewählt ist und die Vorlagen der Datei.
 */
const props = defineProps({ index: { type: String, required: true } });

const store = useEditorStore();
const router = useRouter();

/** Die Reviere mit Farbe und Zahl der Räume, für die Legende unter dem Gitter. */
const territoryLegend = computed(() =>
  store.territories.map((name) => ({
    name,
    color: store.territoryColors.get(name),
    count: store.territoryUse[name] || 0,
  })),
);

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
  <main class="flex items-start gap-4 p-4">
    <div class="min-w-0 flex-1 space-y-3">
      <MapTabs />
      <section class="panel space-y-3">
        <MapSettings />
        <ToolBar />
      </section>
      <section class="panel overflow-auto">
        <MapGrid />
        <ColorLegend
          title="Reviere"
          :entries="territoryLegend"
          :active="store.tool === 'territory' ? store.territoryBrush : ''"
          test-id="territory-legend"
          @pick="store.paintTerritory"
        />
      </section>
      <ProblemList />
    </div>
    <aside class="sticky top-4 max-h-[calc(100vh-2rem)] w-[440px] shrink-0 space-y-4 overflow-y-auto">
      <RoomForm v-if="store.selectedRoom" :room="store.selectedRoom" />
      <TransitionForm v-else-if="store.selectedTransition" :transition="store.selectedTransition" />
      <TemplateForm v-else-if="store.selectedTemplate" :template="store.selectedTemplate" />
      <section v-else class="panel" data-test="nothing-selected">
        <h2 class="panel-title">Nichts ausgewählt</h2>
        <p class="text-sm text-neutral-400">Einen Raum, einen Übergang oder eine Vorlage anklicken, um sie zu bearbeiten.</p>
      </section>
      <TemplateList />
      <StockList />
    </aside>
  </main>
</template>
