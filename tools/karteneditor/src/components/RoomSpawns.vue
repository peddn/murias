<script setup>
import { formatDelay } from "../lib/format.js";
import { useDialogStore } from "../stores/dialog.js";
import { useEditorStore } from "../stores/editor.js";
import PrototypeSelect from "./PrototypeSelect.vue";

/** Revier, feste Gegner und feste Dinge eines Raums. */
const props = defineProps({ room: { type: Object, required: true } });
const store = useEditorStore();
const dialog = useDialogStore();

const NEW = "\u0000neu";

async function chooseTerritory(event) {
  const chosen = event.target.value;
  if (chosen !== NEW) return store.setTerritory(props.room, chosen || null);
  event.target.value = props.room.territory ?? "";
  const name = await dialog.prompt({
    title: "Neues Revier",
    label: "Name des Reviers (Kleinbuchstaben, Ziffern und _)",
    confirm: "Anlegen",
    check: (value) => store.territoryNameError(value),
  });
  if (name !== null) store.setTerritory(props.room, name);
}

function number(event) {
  const text = event.target.value.trim();
  return text === "" ? "" : Number(text);
}
</script>

<template>
  <section class="mt-4" data-test="room-spawns">
    <h3 class="text-sm font-medium text-neutral-200">Revier, feste Gegner und Dinge</h3>
    <label class="label" for="room-territory">Revier</label>
    <select
      id="room-territory"
      class="field"
      :value="room.territory ?? ''"
      data-test="room-territory"
      @change="chooseTerritory"
    >
      <option value="">(kein Revier)</option>
      <option v-for="name in store.territories" :key="name" :value="name">{{ name }}</option>
      <option :value="NEW">+ Neues Revier …</option>
    </select>

    <div class="mt-3 flex items-center justify-between gap-2">
      <span class="text-xs text-neutral-400">
        Feste Gegner stehen in diesem Raum und kommen nach ihrer Wartezeit zurück, auch vor Spielern.
      </span>
      <button class="btn shrink-0" data-test="fixed-add" @click="store.addFixed(room)">+ Fester Gegner</button>
    </div>
    <ul v-if="room.fixed?.length" class="mt-1 space-y-1.5">
      <li v-for="(fixed, index) in room.fixed" :key="index" class="flex items-center gap-1.5" data-test="fixed">
        <div class="min-w-0 flex-1">
          <PrototypeSelect v-model="fixed.prototype" test-id="fixed-prototype" />
        </div>
        <input
          class="field w-24"
          type="number"
          min="0"
          title="Wartezeit in Sekunden"
          :value="fixed.delay"
          data-test="fixed-delay"
          @input="fixed.delay = number($event)"
        />
        <span class="w-20 shrink-0 text-xs text-neutral-500">{{ formatDelay(fixed.delay) }}</span>
        <button
          class="btn btn-ghost px-1.5"
          title="Diesen festen Gegner entfernen"
          data-test="fixed-remove"
          @click="store.removeFixed(room, index)"
        >
          ×
        </button>
      </li>
    </ul>

    <div class="mt-3 flex items-center justify-between gap-2">
      <span class="text-xs text-neutral-400">
        Feste Dinge liegen in diesem Raum und kommen mit dem Reset des Reviers zurück, wenn sie fehlen.
      </span>
      <button class="btn shrink-0" data-test="item-add" @click="store.addItem(room)">+ Festes Ding</button>
    </div>
    <ul v-if="room.items?.length" class="mt-1 space-y-1.5">
      <li v-for="(item, index) in room.items" :key="index" class="flex items-center gap-1.5" data-test="item">
        <div class="min-w-0 flex-1">
          <PrototypeSelect v-model="item.prototype" kind="item" test-id="item-prototype" />
        </div>
        <button
          class="btn btn-ghost px-1.5"
          title="Dieses feste Ding entfernen"
          data-test="item-remove"
          @click="store.removeItem(room, index)"
        >
          ×
        </button>
      </li>
    </ul>
  </section>
</template>
