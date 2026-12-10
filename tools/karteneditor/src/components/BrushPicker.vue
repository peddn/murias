<script setup>
/**
 * Eine Auswahl, was gemalt oder übertragen wird, und der Knopf, der das
 * Werkzeug dafür einschaltet. Für Vorlagen und Reviere; gedacht auch für
 * die Ebenen der Wildnis (Biome, Regionen).
 */
defineProps({
  /** Die Beschriftung der Gruppe in der Werkzeugleiste. */
  label: { type: String, required: true },
  /** Der gewählte Wert. */
  value: { type: String, default: "" },
  /** Die Werte zur Wahl: `[{ value, label }]`. */
  options: { type: Array, required: true },
  /** Was der leere Wert heißt, etwa „(wählen)“ oder „(kein Revier)“. */
  placeholder: { type: String, required: true },
  /** Wenn gesetzt, steht am Ende ein Eintrag, der einen neuen Wert anlegt. */
  createLabel: { type: String, default: "" },
  /** Die Beschriftung des Knopfs. */
  button: { type: String, required: true },
  /** Ob das Werkzeug gerade eingeschaltet ist. */
  active: { type: Boolean, default: false },
  /** Ob der Knopf gesperrt ist. */
  disabled: { type: Boolean, default: false },
  /** Die Erklärung beim Darüberfahren. */
  title: { type: String, default: "" },
  /** Kennung für die Tests im Browser. */
  testId: { type: String, required: true },
});
const emit = defineEmits(["choose", "create", "activate"]);

const CREATE = "\u0000neu";

function onChange(event) {
  const chosen = event.target.value;
  if (chosen === CREATE) {
    // die Auswahl springt zurück; der neue Wert kommt über „create“
    event.target.value = event.target.dataset.value;
    return emit("create");
  }
  emit("choose", chosen);
}
</script>

<template>
  <div class="flex items-center gap-1">
    <span class="group-label">{{ label }}</span>
    <select
      class="field w-40"
      :value="value"
      :data-value="value"
      :title="title"
      :data-test="`${testId}-select`"
      @change="onChange"
    >
      <option value="">{{ placeholder }}</option>
      <option v-for="option in options" :key="option.value" :value="option.value">{{ option.label }}</option>
      <option v-if="createLabel" :value="CREATE">{{ createLabel }}</option>
    </select>
    <button
      class="btn"
      :class="{ 'btn-active': active }"
      :title="title"
      :disabled="disabled"
      :data-tool="testId"
      @click="emit('activate')"
    >
      {{ button }}
    </button>
  </div>
</template>
