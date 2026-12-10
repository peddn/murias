/**
 * Farben für Werte, die man auf Felder malt: Reviere in den Karten der
 * Orte, später etwa Biome und Regionen der Wildnis. Gedämpfte Töne, die
 * auf dem dunklen Hintergrund unterscheidbar bleiben, ohne zu leuchten.
 */
export const PALETTE = [
  { fill: "#1e3a5f", border: "#5b8fc7", text: "#cfe0f3" },
  { fill: "#1f4d3a", border: "#5fae8a", text: "#d0ecdf" },
  { fill: "#4a2f5c", border: "#a57cc4", text: "#e6d6f1" },
  { fill: "#5a3a1f", border: "#c48a52", text: "#f1dcc6" },
  { fill: "#5a2333", border: "#c26b84", text: "#f2d2dc" },
  { fill: "#1f4d4d", border: "#5fb0b0", text: "#cfecec" },
  { fill: "#4d4a1f", border: "#b3ad5c", text: "#ecead0" },
  { fill: "#3a3f4d", border: "#8f98ad", text: "#dde1ea" },
];

/**
 * Ordnet Werten ihre Farben zu: nach den Namen sortiert, reihum aus der
 * Palette. Dieselben Namen ergeben so immer dieselben Farben.
 *
 * @param {Iterable<string>} names Die Werte; leere und doppelte zählen nicht.
 * @returns {Map<string, object>} Wert zu `{ fill, border, text }`.
 */
export function colorsFor(names) {
  const sorted = [...new Set(names)].filter(Boolean).sort();
  return new Map(sorted.map((name, index) => [name, PALETTE[index % PALETTE.length]]));
}
