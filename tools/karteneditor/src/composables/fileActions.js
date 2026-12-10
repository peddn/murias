import { useRouter } from "vue-router";

import { FILE_NAME } from "../lib/api.js";
import { forgetFile, openFile, saveFile } from "../lib/files.js";
import { useDialogStore } from "../stores/dialog.js";
import { useEditorStore } from "../stores/editor.js";

/**
 * Was die Knöpfe rund um Dateien tun: laden, speichern, ins Spiel bringen,
 * ein- und ausführen. Die Rückfragen dabei stellt das Fenster aus
 * `stores/dialog.js`; den Stand ändert `stores/editor.js`.
 */
export function useFileActions() {
  const store = useEditorStore();
  const dialog = useDialogStore();
  const router = useRouter();

  /** Fragt nach, bevor ungespeicherte Änderungen verloren gehen. */
  async function mayDiscard() {
    if (!store.dirty) return true;
    return dialog.confirm({
      title: "Ungespeicherte Änderungen verwerfen?",
      message: "Was du seit dem letzten Speichern geändert hast, geht verloren.",
      confirm: "Verwerfen",
      danger: true,
    });
  }

  /** Lädt eine Datei vom Server. */
  async function loadFromServer(name) {
    if (!name) return store.say("Erst eine Datei in der Liste wählen.");
    if (!(await mayDiscard())) return;
    if (await store.loadFromServer(name)) {
      forgetFile();
      router.push("/karte/0");
    }
  }

  /** Fragt nach dem Namen für eine neue Datei auf dem Server; `null` heißt abgebrochen. */
  async function askFileName() {
    const name = await dialog.prompt({
      title: "Auf dem Server speichern",
      message: "Die Karten sind noch keine Datei auf dem Server.",
      label: "Name der Datei (Kleinbuchstaben, Ziffern und _)",
      confirm: "Speichern",
      check: (value) => (FILE_NAME.test(value) ? "" : "Nur Kleinbuchstaben, Ziffern und _."),
    });
    if (name === null) return null;
    if (!store.files.some((file) => file.name === name)) return name;
    const overwrite = await dialog.confirm({
      title: `„${name}“ überschreiben?`,
      message: "Eine Datei mit diesem Namen gibt es auf dem Server schon.",
      confirm: "Überschreiben",
      danger: true,
    });
    return overwrite ? name : null;
  }

  /**
   * Speichert auf dem Server; fragt nach einem Namen, wenn die Datei noch
   * keinen hat, und nach, wenn sie sich auf dem Server geändert hat.
   *
   * @returns {Promise<boolean>} Ob gespeichert wurde.
   */
  async function save() {
    const name = store.serverName || (await askFileName());
    if (!name) return false;
    const result = await store.saveToServer(name);
    if (result !== "changed") return result === "saved";
    const choice = await dialog.choose({
      title: "Die Datei hat sich auf dem Server geändert",
      message:
        "Seit du sie geladen hast, hat sie sich geändert, etwa durch git pull oder in einem anderen Fenster.\n\n" +
        "Überschreibst du sie, geht verloren, was sich dort geändert hat. Mit „Als Datei holen“ sicherst du " +
        "deinen Stand auf deinem Rechner und kannst danach den Stand des Servers laden.",
      choices: [
        { value: "export", label: "Als Datei holen" },
        { value: "overwrite", label: "Überschreiben", kind: "danger" },
      ],
    });
    if (choice === "overwrite") return (await store.saveToServer(name, { overwrite: true })) === "saved";
    if (choice === "export") await exportFile();
    else store.say("Nicht gespeichert, die Datei auf dem Server hat sich geändert.");
    return false;
  }

  /** Bringt die offene Datei ins Spiel; Ungespeichertes wird vorher gespeichert. */
  async function bringIntoGame() {
    const sure = await dialog.confirm({
      title: `„${store.serverName}“ ins Spiel bringen?`,
      message:
        (store.dirty ? "Deine Änderungen werden vorher gespeichert.\n\n" : "") +
        "Der Server führt evennia xyzgrid add und spawn aus und lädt danach neu; alle Spieler sehen " +
        "die Meldung über den Neustart.\n\n" +
        "Räume, die du aus der Karte gestrichen hast, werden samt allem, was darin liegt, gelöscht.",
      confirm: "Ins Spiel bringen",
    });
    if (!sure) return;
    if (store.dirty && !(await save())) return;
    await store.bringIntoGame();
  }

  /** Liest eine Kartendatei vom eigenen Rechner ein. */
  async function importFile() {
    if (!(await mayDiscard())) return;
    try {
      const file = await openFile();
      if (file && store.load(file.text, file.name)) router.push("/karte/0");
    } catch (error) {
      store.say("Nicht geöffnet: " + error.message);
    }
  }

  /** Holt den Stand als Datei auf den eigenen Rechner. */
  async function exportFile() {
    try {
      const saved = await saveFile(store.text, store.filename, false);
      if (saved) store.say(saved.downloaded ? "Als Datei heruntergeladen." : "Als Datei gespeichert.");
    } catch (error) {
      store.say("Nicht gespeichert: " + error.message);
    }
  }

  /** Verwirft alles und beginnt mit einer leeren Karte. */
  async function startOver() {
    const sure = await dialog.confirm({
      title: "Neu anfangen?",
      message: store.dirty
        ? "Alles verwerfen, auch was noch nicht gespeichert ist, und mit einer leeren Karte beginnen."
        : "Mit einer leeren Karte beginnen. Die Datei auf dem Server bleibt, wie sie ist.",
      confirm: "Neu anfangen",
      danger: store.dirty,
    });
    if (!sure) return;
    forgetFile();
    store.reset();
    router.push("/karte/0");
  }

  return { loadFromServer, save, bringIntoGame, importFile, exportFile, startOver };
}
