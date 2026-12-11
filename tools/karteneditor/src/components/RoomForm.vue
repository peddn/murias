<script setup>
import { computed, ref } from "vue";

import { resolveRoom } from "../lib/karten.js";
import { useDialogStore } from "../stores/dialog.js";
import { useEditorStore } from "../stores/editor.js";
import RoomSpawns from "./RoomSpawns.vue";
import TextFields from "./TextFields.vue";

/**
 * Der gewählte Raum: seine Vorlage, Name, Beschreibung und Einzelheiten,
 * dazu die Einzelheiten, die er von der Vorlage übernimmt.
 */
const props = defineProps({ room: { type: Object, required: true } });

const store = useEditorStore();
const dialog = useDialogStore();
const fields = ref(null);
const resolved = computed(() => resolveRoom(props.room, store.project.templates));
/** Die gewählte Raumklasse, wenn der Server sie kennt. */
const behavior = computed(() => store.roomClasses.find((entry) => entry.key === props.room.typeclass) ?? null);

/** Macht aus dem Raum eine Vorlage; er übernimmt danach alles von ihr. */
async function makeTemplate() {
  const name = await dialog.prompt({
    title: "Als Vorlage übernehmen",
    message:
      "Name, Beschreibung und Einzelheiten dieses Raums wandern in eine neue Vorlage. Der Raum übernimmt sie " +
      "dann von dort, und du kannst die Vorlage auf weitere Räume übertragen.",
    label: "Name der Vorlage",
    value: props.room.key,
    confirm: "Vorlage anlegen",
    check: (value) => store.templateNameError(value),
  });
  if (name !== null) store.templateFromRoom(props.room, name);
}

/** Übernimmt eine geerbte Einzelheit in den Raum, um sie hier anders zu fassen. */
function adapt(detail) {
  fields.value.addDetail(detail.words.join(", "), detail.text);
}
</script>

<template>
  <section class="panel" data-test="room-form">
    <div class="flex items-baseline justify-between gap-2">
      <h2 class="panel-title">Raum ({{ room.x }}, {{ room.y }})</h2>
      <button class="btn btn-ghost" data-test="template-from-room" @click="makeTemplate">Als Vorlage übernehmen</button>
    </div>

    <label class="label" for="room-template">Vorlage</label>
    <div class="flex gap-1.5">
      <select
        id="room-template"
        class="field"
        :value="room.template ?? ''"
        data-test="room-template"
        @change="store.assignTemplate(room, $event.target.value || null)"
      >
        <option value="">(keine)</option>
        <option v-if="room.template && !resolved.template" :value="room.template">
          {{ room.template }} (gibt es nicht)
        </option>
        <option v-for="template in store.project.templates" :key="template.name" :value="template.name">
          {{ template.name }}
        </option>
      </select>
      <button
        v-if="resolved.template"
        class="btn"
        title="Die Vorlage bearbeiten; Änderungen gelten für alle Räume mit ihr"
        data-test="edit-template"
        @click="store.selectTemplate(resolved.template.name)"
      >
        Bearbeiten
      </button>
    </div>

    <label class="label" for="room-behavior">Verhalten</label>
    <select
      id="room-behavior"
      class="field"
      title="Eine Raumklasse aus dem Code des Spiels (world/nereid/raeume/, eine Datei je Ort), für Räume mit eigenen Befehlen oder Reaktionen"
      :value="room.typeclass ?? ''"
      data-test="room-behavior"
      @change="store.setBehavior(room, $event.target.value || null)"
    >
      <option value="">(gewöhnlicher Raum)</option>
      <option v-if="room.typeclass && !behavior" :value="room.typeclass">{{ room.typeclass }} (gibt es nicht)</option>
      <option v-for="entry in store.roomClasses" :key="entry.key" :value="entry.key">{{ entry.name }}</option>
    </select>
    <p v-if="behavior?.doc" class="mt-1 text-xs text-neutral-500" data-test="room-behavior-doc">{{ behavior.doc }}</p>
    <p v-for="error in store.roomErrors" :key="error" class="mt-1 text-xs text-red-300" data-test="room-behavior-error">
      {{ error }}
    </p>

    <TextFields
      ref="fields"
      :holder="room"
      :inherited-key="resolved.template ? resolved.template.key : ''"
      :inherited-desc="resolved.template ? resolved.template.desc : ''"
      :inherited-messages="resolved.messagesInherited ? resolved.messages : []"
    />

    <section v-if="resolved.inherited.length" class="mt-4" data-test="inherited">
      <h3 class="text-sm font-medium text-neutral-200">
        Aus der Vorlage <span class="text-neutral-500">({{ resolved.inherited.length }})</span>
      </h3>
      <p class="text-xs text-neutral-500">Eine eigene Einzelheit mit demselben Wort geht vor.</p>
      <ul class="mt-1 divide-y divide-neutral-800 rounded-md border border-dashed border-neutral-700">
        <li
          v-for="detail in resolved.inherited"
          :key="detail.words.join()"
          class="flex items-baseline gap-2 px-2 py-1.5 text-sm"
          data-test="inherited-detail"
        >
          <span class="shrink-0 text-neutral-300">{{ detail.words.join(", ") }}</span>
          <span class="truncate text-neutral-500">{{ detail.text }}</span>
          <button
            class="btn btn-ghost ml-auto shrink-0 py-0"
            title="Als eigene Einzelheit in diesen Raum übernehmen und hier anders fassen"
            data-test="adapt-detail"
            @click="adapt(detail)"
          >
            Hier anpassen
          </button>
        </li>
      </ul>
    </section>

    <RoomSpawns :room="room" />
  </section>
</template>
