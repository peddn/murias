import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";

import { useDialogStore } from "./dialog.js";

let dialog;

beforeEach(() => {
  setActivePinia(createPinia());
  dialog = useDialogStore();
});

describe("Rückfragen", () => {
  it("bestätigen oder abbrechen", async () => {
    const asked = dialog.confirm({ title: "Löschen?", message: "Wirklich?", confirm: "Löschen", danger: true });
    expect(dialog.current).toMatchObject({ title: "Löschen?", message: "Wirklich?" });
    expect(dialog.current.choices.map((choice) => [choice.label, choice.kind])).toEqual([
      ["Abbrechen", "plain"],
      ["Löschen", "danger"],
    ]);
    dialog.answer(true);
    expect(await asked).toBe(true);
    expect(dialog.current).toBe(null);
    const again = dialog.confirm({ title: "Noch einmal?" });
    dialog.cancel();
    expect(await again).toBe(false);
  });

  it("nach einem Text fragen und ihn prüfen", async () => {
    const asked = dialog.prompt({
      title: "Name",
      value: "  alt ",
      check: (value) => (value === "x" ? "Schon vergeben." : ""),
    });
    expect(dialog.current.input.value).toBe("  alt ");
    dialog.current.input.value = "x";
    dialog.answer(true);
    // abgelehnt: das Fenster bleibt offen und sagt warum
    expect(dialog.current.input.error).toBe("Schon vergeben.");
    dialog.current.input.value = "  neu ";
    dialog.answer(true);
    expect(await asked).toBe("neu");
    const cancelled = dialog.prompt({ title: "Name" });
    dialog.cancel();
    expect(await cancelled).toBe(null);
  });

  it("zwischen mehreren Möglichkeiten wählen", async () => {
    const asked = dialog.choose({
      title: "Geändert",
      choices: [
        { value: "overwrite", label: "Überschreiben", kind: "danger" },
        { value: "export", label: "Als Datei holen" },
      ],
    });
    expect(dialog.current.choices.map((choice) => choice.label)).toEqual(["Abbrechen", "Überschreiben", "Als Datei holen"]);
    dialog.answer("export");
    expect(await asked).toBe("export");
  });

  it("eine neue Frage beendet die alte wie Abbrechen", async () => {
    const first = dialog.confirm({ title: "Eins" });
    const second = dialog.confirm({ title: "Zwei" });
    expect(await first).toBe(false);
    expect(dialog.current.title).toBe("Zwei");
    dialog.answer(true);
    expect(await second).toBe(true);
  });
});
