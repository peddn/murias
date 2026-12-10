/**
 * Karten auf dem Server lesen und speichern.
 *
 * Die Adressen bedient `web/website/views/karteneditor.py` des Spiels. Jede
 * Funktion wirft bei einem Fehler einen `Error`, dessen Text dem Benutzer
 * gezeigt werden kann.
 */

const BASE = import.meta.env.BASE_URL + "api/karten/";

/** Was ein Name einer Kartendatei sein darf (ohne ".json"). */
export const FILE_NAME = /^[a-z0-9_]+$/;

/** Das Kennzeichen, mit dem Django Anfragen dieser Seite von fremden unterscheidet. */
function csrfToken() {
  const match = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : "";
}

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(BASE + path, { credentials: "same-origin", ...options });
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
    throw new Error((data && data.error) || `Der Server antwortet mit Fehler ${response.status}.`);
  }
  if (data === null) throw new Error("Der Server hat nichts Lesbares geantwortet.");
  return data;
}

/**
 * Die Kartendateien auf dem Server.
 *
 * @returns {Promise<Array>} Je Datei `{ name, maps: [zcoord, …], error? }`.
 */
export async function listFiles() {
  return (await request("")).files;
}

/** Der Inhalt einer Kartendatei, ungeprüft. */
export function readFile(name) {
  return request(`${encodeURIComponent(name)}/`);
}

/**
 * Speichert eine Kartendatei auf dem Server.
 *
 * @param {string} text Der Text der Datei, wie `toJson` ihn schreibt.
 */
export function writeFile(name, text) {
  return request(`${encodeURIComponent(name)}/`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken() },
    body: text,
  });
}
