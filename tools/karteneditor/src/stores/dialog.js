import { defineStore } from "pinia";
import { ref } from "vue";

/**
 * Rückfragen in einem Fenster über dem Editor (`AppDialog.vue` zeigt es).
 *
 * Jede Frage liefert ein Versprechen, das sich mit der Antwort erfüllt:
 *
 *   if (await dialog.confirm({ title: "Löschen?", confirm: "Löschen", danger: true })) …
 *   const name = await dialog.prompt({ title: "Name", check: (value) => fehler });
 *   const choice = await dialog.choose({ title: "…", choices: [{ value, label, kind }] });
 *
 * Abbrechen (Knopf, Escape, Klick daneben) ergibt `false`, `null` bzw.
 * `null`. Es ist immer höchstens eine Frage offen; eine neue beendet die
 * alte wie Abbrechen.
 */
export const useDialogStore = defineStore("dialog", () => {
  /**
   * Die offene Frage: `{ title, message, choices: [{ value, label, kind }],
   * input?: { label, value, error, check } }`, oder `null`.
   */
  const current = ref(null);
  // was die offene Frage beim Antworten tut; gehört nicht zum Stand
  let finish = null;
  let cancelValue = null;

  function open(question, onCancel) {
    if (finish) cancel();
    current.value = question;
    cancelValue = onCancel;
    return new Promise((resolve) => {
      finish = resolve;
    });
  }

  function close(value) {
    const resolve = finish;
    finish = null;
    current.value = null;
    if (resolve) resolve(value);
  }

  /** Die Antwort: der Wert der gewählten Möglichkeit. */
  function answer(value) {
    const input = current.value?.input;
    if (input && value !== null && value !== false) {
      const text = input.value.trim();
      const error = input.check ? input.check(text) : "";
      if (error) {
        input.error = error;
        return;
      }
      return close(text);
    }
    close(value);
  }

  function cancel() {
    close(cancelValue);
  }

  const abort = { value: null, label: "Abbrechen", kind: "plain" };

  /**
   * Fragt, ob etwas geschehen soll.
   *
   * @returns {Promise<boolean>}
   */
  function confirm({ title, message = "", confirm: label = "OK", danger = false }) {
    const choices = [{ ...abort, value: false }, { value: true, label, kind: danger ? "danger" : "primary" }];
    return open({ title, message, choices }, false);
  }

  /**
   * Fragt nach einem Text. `check` bekommt ihn ohne Leerzeichen am Rand und
   * gibt eine Begründung zurück, wenn er nicht taugt; das Fenster bleibt
   * dann offen.
   *
   * @returns {Promise<string|null>}
   */
  function prompt({ title, message = "", label = "", value = "", confirm: action = "OK", check = null }) {
    const choices = [abort, { value: true, label: action, kind: "primary" }];
    return open({ title, message, choices, input: { label, value, error: "", check } }, null);
  }

  /**
   * Lässt zwischen mehreren Möglichkeiten wählen; Abbrechen steht immer
   * dabei.
   *
   * @returns {Promise<*>} Der `value` der gewählten Möglichkeit, oder `null`.
   */
  function choose({ title, message = "", choices }) {
    return open({ title, message, choices: [abort, ...choices.map((choice) => ({ kind: "plain", ...choice }))] }, null);
  }

  return { current, answer, cancel, confirm, prompt, choose };
});
