<script setup>
import { computed, ref, watch } from "vue";

import { CROSSINGS, FEATURES, GENDERS } from "../lib/karten.js";
import { useEditorStore } from "../stores/editor.js";

/**
 * Der gewählte Weg und sein Zusatz: eine Tür (Wort, Schlüssel,
 * Anfangszustand) oder ein Durchgang (Eingaben, Gegner, Texte).
 */
const props = defineProps({ link: { type: Object, required: true } });
const store = useEditorStore();

const crossing = computed(() => CROSSINGS.includes(props.link.symbol));

// Die Eingaben eines Durchgangs, eine je Zeile, so wie sie getippt werden;
// der Editor bekommt sie ohne leere Zeilen.
const commandText = ref("");
watch(
  () => [props.link, props.link.feature],
  () => (commandText.value = (props.link.commands || []).join("\n")),
  { immediate: true },
);

function onCommands(event) {
  commandText.value = event.target.value;
  store.setCommands(props.link, commandText.value);
}

/** Ein Textfeld des Zusatzes: leer heißt, die Angabe fällt weg. */
function setText(field, value) {
  if (value) props.link[field] = value;
  else delete props.link[field];
}
</script>

<template>
  <section class="panel" data-test="link-form">
    <h2 class="panel-title">Weg „{{ link.symbol }}“ bei ({{ link.gx / 2 }}, {{ link.gy / 2 }})</h2>
    <p v-if="crossing" class="text-sm text-neutral-400">Eine Kreuzung kann keine Tür und kein Durchgang sein.</p>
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

      <template v-if="link.feature === 'door'">
        <div class="grid grid-cols-[1fr_6rem] gap-2">
          <label class="block">
            <span class="label">Wort</span>
            <input
              class="field"
              type="text"
              placeholder="Tür"
              :value="link.noun ?? ''"
              data-test="door-noun"
              @input="setText('noun', $event.target.value.trim())"
            />
          </label>
          <label class="block">
            <span class="label">Artikel</span>
            <select
              class="field"
              :value="link.gender ?? 'f'"
              data-test="door-gender"
              @change="setText('gender', $event.target.value === 'f' ? '' : $event.target.value)"
            >
              <option v-for="(article, gender) in GENDERS" :key="gender" :value="gender">{{ article }}</option>
            </select>
          </label>
        </div>
        <label class="block">
          <span class="label">Beschreibung (bei „schau {{ (link.noun || 'Tür').toLowerCase() }}“, vor dem Zustand)</span>
          <textarea
            class="field"
            rows="3"
            :value="link.desc ?? ''"
            data-test="door-desc"
            @input="setText('desc', $event.target.value)"
          ></textarea>
        </label>
        <label class="mt-3 flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            :checked="link.closed !== false"
            data-test="link-closed"
            @change="store.setLinkFlag(link, 'closed', $event.target.checked)"
          />
          Am Anfang geschlossen
        </label>
        <label class="block">
          <span class="label">Schlüssel (Kennung; leer: kein Schloss)</span>
          <input
            class="field"
            type="text"
            placeholder="etwa kellertuer"
            :value="link.key ?? ''"
            data-test="door-key"
            @input="setText('key', $event.target.value.trim())"
          />
        </label>
        <label class="mt-3 flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            :checked="Boolean(link.locked)"
            :disabled="link.closed === false"
            data-test="link-locked"
            @change="store.setLinkFlag(link, 'locked', $event.target.checked)"
          />
          Am Anfang abgeschlossen
        </label>
        <p class="mt-3 text-xs text-neutral-500">
          Beide Ausgänge an den Enden des Wegs werden zu dieser Tür: „öffne {{ (link.noun || 'Tür').toLowerCase() }}“,
          „schließe {{ (link.noun || 'Tür').toLowerCase() }}“, mit passendem Schlüssel auch „… ab“ und „… auf“.
          Durch eine geschlossene Tür kommt niemand. Einen Schlüssel schreibst du in world/prototypes.py mit
          derselben Kennung. Ein erneutes „Ins Spiel bringen“ ändert den Zustand einer Tür nicht, die schon im
          Spiel ist.
        </p>
      </template>

      <template v-else-if="link.feature === 'passage'">
        <label class="block">
          <span class="label">Eingaben (eine je Zeile)</span>
          <textarea
            class="field"
            rows="3"
            placeholder="zwänge durch spalt"
            :value="commandText"
            data-test="passage-commands"
            @input="onCommands"
          ></textarea>
        </label>
        <label class="mt-3 flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            :checked="Boolean(link.mobs)"
            data-test="passage-mobs"
            @change="store.setLinkFlag(link, 'mobs', $event.target.checked)"
          />
          Gegner dürfen hindurch
        </label>
        <label class="block">
          <span class="label">Text für dich</span>
          <textarea
            class="field"
            rows="2"
            :value="link.text_self ?? ''"
            data-test="passage-text-self"
            @input="setText('text_self', $event.target.value)"
          ></textarea>
        </label>
        <label class="block">
          <span class="label">Text für die anderen im Raum ({Wer} für den, der geht)</span>
          <textarea
            class="field"
            rows="2"
            :value="link.text_others ?? ''"
            data-test="passage-text-others"
            @input="setText('text_others', $event.target.value)"
          ></textarea>
        </label>
        <label class="block">
          <span class="label">Text bei der Ankunft im neuen Raum</span>
          <textarea
            class="field"
            rows="2"
            :value="link.text_arrive ?? ''"
            data-test="passage-text-arrive"
            @input="setText('text_arrive', $event.target.value)"
          ></textarea>
        </label>
        <p class="mt-3 text-xs text-neutral-500">
          Durch einen Durchgang kommt man nur mit einer seiner Eingaben, nicht über die Richtung; unter „Ausgänge“
          steht er nicht. Groß- und Kleinschreibung und doppelte Leerzeichen spielen keine Rolle. Ohne Texte ist es
          eine gewöhnliche Bewegung. Die Gegenseite auf der anderen Karte bekommt einen eigenen Durchgang, etwa mit
          „klettere loch hoch“.
        </p>
      </template>

      <p v-else class="mt-3 text-xs text-neutral-500">
        Ein Zusatz macht aus dem Weg eine Tür oder einen Durchgang. Er gilt für die Ausgänge der Räume an seinen
        Enden, auch über einen Übergang auf eine andere Karte; die Gegenseite dort braucht ihren eigenen Zusatz.
      </p>
    </template>
  </section>
</template>
