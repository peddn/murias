/**
 * Dateien öffnen und speichern im Browser.
 *
 * Wo der Browser es erlaubt (Chrome und Edge auf einer sicheren Seite),
 * schreibt der Editor direkt in die geöffnete Datei. Sonst wird die Datei
 * über ein Eingabefeld gewählt und beim Speichern heruntergeladen.
 */

const TYPES = [{ description: "Kartendatei", accept: { "application/json": [".json"] } }];

/** Die Datei, in die "Speichern" schreibt; nur wo der Browser das kann. */
let handle = null;

/** Ob der Browser direkt in Dateien schreiben kann. */
export function canWriteFiles() {
  return typeof window.showOpenFilePicker === "function";
}

export function forgetFile() {
  handle = null;
}

/**
 * Lässt eine Datei wählen und liest sie.
 *
 * @returns {Promise<{text: string, name: string} | null>} `null`, wenn der
 *   Benutzer abbricht.
 */
export async function openFile() {
  if (canWriteFiles()) {
    try {
      const [picked] = await window.showOpenFilePicker({ types: TYPES });
      const file = await picked.getFile();
      handle = picked;
      return { text: await file.text(), name: file.name };
    } catch (error) {
      if (error.name === "AbortError") return null;
      throw error;
    }
  }
  return new Promise((resolve) => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = ".json,application/json";
    input.onchange = async () => {
      const file = input.files[0];
      handle = null;
      resolve(file ? { text: await file.text(), name: file.name } : null);
    };
    input.oncancel = () => resolve(null);
    input.click();
  });
}

/**
 * Speichert einen Text als Datei.
 *
 * @param {boolean} askForPlace Ob nach dem Ort gefragt wird ("Speichern unter").
 * @returns {Promise<{name: string, downloaded: boolean} | null>} Wie die
 *   Datei jetzt heißt und ob sie als Download gespeichert wurde; `null`,
 *   wenn der Benutzer abbricht.
 */
export async function saveFile(text, name, askForPlace) {
  try {
    if (askForPlace && typeof window.showSaveFilePicker === "function") {
      handle = await window.showSaveFilePicker({ suggestedName: name, types: TYPES });
    }
    if (handle) {
      const writable = await handle.createWritable();
      await writable.write(text);
      await writable.close();
      return { name: handle.name, downloaded: false };
    }
  } catch (error) {
    if (error.name === "AbortError") return null;
    throw error;
  }
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([text], { type: "application/json" }));
  link.download = name;
  link.click();
  URL.revokeObjectURL(link.href);
  return { name, downloaded: true };
}

/** Legt einen Text in die Zwischenablage. */
export async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // ohne sichere Seite (HTTP) gibt es die Zwischenablage nur auf dem alten Weg
    const area = document.createElement("textarea");
    area.value = text;
    document.body.append(area);
    area.select();
    document.execCommand("copy");
    area.remove();
  }
}
