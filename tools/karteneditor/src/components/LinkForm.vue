<script setup>
import { computed } from "vue";

import { CROSSINGS, FEATURES } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";

/** Der gewählte Weg: sein Zusatz (Tür, Loch) und bei einer Tür ihr Anfangszustand. */
const props = defineProps({ link: { type: Object, required: true } });
const store = useEditorStore();

const crossing = computed(() => CROSSINGS.includes(props.link.symbol));
</script>

<template>
  <section class="panel" data-test="link-form">
    <h2 class="panel-title">Weg „{{ link.symbol }}“ bei ({{ link.gx / 2 }}, {{ link.gy / 2 }})</h2>
    <p v-if="crossing" class="text-sm text-neutral-400">Eine Kreuzung kann keine Tür und kein Loch sein.</p>
    <template v-else>
      <label class="label" for="link-feature">Zusatz</label>
      <select
        id="link-feature"
        class="field"
        :value="link.feature ?? ''"
        data-test="link-feature"
        @change="store.setFeature(link, $event.target.value || null)"
      >
        <option value="">(keiner, ein gewöhnlicher Weg)</option>
        <option v-for="(label, value) in FEATURES" :key="value" :value="value">{{ label }}</option>
      </select>
      <label v-if="link.feature === 'door'" class="mt-3 flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          :checked="link.closed !== false"
          data-test="link-closed"
          @change="store.setDoorClosed(link, $event.target.checked)"
        />
        Am Anfang geschlossen
      </label>
      <p class="mt-3 text-xs text-neutral-500">
        <template v-if="link.feature === 'door'">
          Beide Ausgänge an den Enden des Wegs werden zu einer Tür, die man mit „öffne tür“ und „schließe tür“
          bedient. Durch eine geschlossene Tür kommt niemand, auch kein Gegner. Ein erneutes „Ins Spiel bringen“
          ändert eine Tür nicht, die schon im Spiel ist.
        </template>
        <template v-else-if="link.feature === 'hole'">
          Durch ein Loch geht man nicht, man klettert: „klettere loch runter“ und „klettere loch hoch“. Gegner
          kommen nicht hindurch.
        </template>
        <template v-else>
          Ein Zusatz macht aus dem Weg eine Tür oder ein Loch. Er gilt für die Ausgänge der Räume an seinen Enden,
          auch über einen Übergang auf eine andere Karte; die Gegenseite dort braucht denselben Zusatz.
        </template>
      </p>
    </template>
  </section>
</template>
