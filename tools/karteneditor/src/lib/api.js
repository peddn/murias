/**
 * Karten auf dem Server lesen und speichern.
 *
 * Die Adressen bedient `web/website/views/karteneditor.py` des Spiels. Jede
 * Funktion wirft bei einem Fehler einen `Error`, dessen Text dem Benutzer
 * gezeigt werden kann; sein Feld `status` nennt den Status der Antwort, wenn
 * der Server geantwortet hat, das Feld `output` die Ausgabe gescheiterter
 * Befehle, wenn er sie mitschickt.
 *
 * Der Server nennt zu jeder Datei ein Kennzeichen ihrer Fassung (im Kopf
 * `ETag`). Wer es beim Speichern mitschickt, speichert nur, wenn die Datei
 * sich seit dem Laden nicht geändert hat; sonst antwortet der Server mit
 * Status 412 (`CHANGED`).
 */

const BASE = import.meta.env.BASE_URL + "api/karten/";
const PROTOTYPES = import.meta.env.BASE_URL + "api/prototypen/";

/** Was ein Name einer Kartendatei sein darf (ohne ".json"). */
export const FILE_NAME = /^[a-z0-9_]+$/;

/** Der Status, mit dem der Server ablehnt, weil die Datei sich geändert hat. */
export const CHANGED = 412;

/** Das Kennzeichen, mit dem Django Anfragen dieser Seite von fremden unterscheidet. */
function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

/**
 * Fragt den Server.
 *
 * @returns {Promise<{data: object, version: string|null}>} Die Antwort und
 *   das Kennzeichen der Fassung, wenn der Server eines nennt.
 */
async function request(path, options = {}, base = BASE) {
  let response;
  try {
    response = await fetch(base + path, { credentials: "same-origin", ...options });
  } catch {
    throw new Error("Der Server ist nicht erreichbar.");
  }
  let data = null;
  try {
    data = await response.json();
  } catch {
    // keine Antwort als JSON: unten gibt es eine allgemeine Meldung
  }
  if (!response.ok) {
    const error = new Error((data && data.error) || `Der Server antwortet mit Fehler ${response.status}.`);
    error.status = response.status;
    if (data && data.output) error.output = data.output;
    throw error;
  }
  if (data === null) throw new Error("Der Server hat nichts Lesbares geantwortet.");
  return { data, version: response.headers.get("ETag") };
}

/**
 * Die Kartendateien auf dem Server.
 *
 * @returns {Promise<{files: Array, developer: boolean, instance: string}>}
 *   Je Datei `{ name, maps: [zcoord, …], module, error? }`; `module` ist das
 *   Kartenmodul, das sie ins Spiel bringt, oder `null`. Dazu, ob das Konto
 *   Dateien ins Spiel bringen darf, und die Kennung des laufenden Servers,
 *   die nach jedem Neuladen eine andere ist.
 */
export async function listFiles() {
  return (await request("")).data;
}

/**
 * Eine Kartendatei.
 *
 * @returns {Promise<{data: object, version: string|null}>} Ihr Inhalt,
 *   ungeprüft, und das Kennzeichen ihrer Fassung.
 */
export function readFile(name) {
  return request(`${encodeURIComponent(name)}/`);
}

/**
 * Speichert eine Kartendatei auf dem Server.
 *
 * @param {string} text Der Text der Datei, wie `toJson` ihn schreibt.
 * @param {string} [version] Die Fassung, die die Datei noch haben muss; ohne
 *   sie wird überschrieben.
 * @returns {Promise<{version: string|null}>} Das Kennzeichen der neuen Fassung.
 */
export async function writeFile(name, text, version) {
  const headers = { "Content-Type": "application/json", "X-CSRFToken": csrfToken() };
  if (version) headers["If-Match"] = version;
  const answer = await request(`${encodeURIComponent(name)}/`, { method: "PUT", headers, body: text });
  return { version: answer.version };
}

/**
 * Bringt eine Kartendatei ins Spiel: Der Server führt `evennia xyzgrid add`
 * und `spawn` aus und lädt sich danach neu.
 *
 * @returns {Promise<{done: string, output: string, instance: string}>} Die
 *   Ausgabe der Befehle und die Kennung des Servers, der gleich neu lädt.
 */
export async function bringIntoGame(name) {
  const answer = await request(`${encodeURIComponent(name)}/ins-spiel/`, {
    method: "POST",
    headers: { "X-CSRFToken": csrfToken() },
  });
  return answer.data;
}

/**
 * Die Gegnerarten, die ein Bestand oder fester Gegner haben kann, die
 * Dinge für feste Dinge und die Raumklassen für das Verhalten eines Raums.
 *
 * @returns {Promise<{prototypes: Array, items: Array, rooms: Array, roomErrors: string[]}>}
 *   Gegner und Dinge je `{ key, name }`, etwa `{ key: "RATTE", name: "Ratte" }`;
 *   Raumklassen je `{ key, name, doc }` (Python-Pfad, Name, erste Zeile der
 *   Beschreibung); `roomErrors` nennt Module mit Raumklassen, die sich
 *   nicht laden lassen.
 */
export async function listPrototypes() {
  const data = (await request("", {}, PROTOTYPES)).data;
  return {
    prototypes: data.prototypes,
    items: data.items ?? [],
    rooms: data.rooms ?? [],
    roomErrors: data.room_errors ?? [],
  };
}
