/**
 * Eine Wartezeit in Sekunden, lesbar: "5 min 30 s", "1 h 30 min".
 *
 * @param {number} seconds Die Sekunden.
 * @returns {string} Der Text; leer, wenn es keine ganze Zahl ab 0 ist.
 */
export function formatDelay(seconds) {
  if (!Number.isInteger(seconds) || seconds < 0) return "";
  if (seconds === 0) return "sofort";
  const hours = Math.floor(seconds / 3600);
  const minutes = Math.floor((seconds % 3600) / 60);
  const rest = seconds % 60;
  const parts = [];
  if (hours) parts.push(`${hours} h`);
  if (minutes) parts.push(`${minutes} min`);
  if (rest && !hours) parts.push(`${rest} s`);
  return parts.join(" ");
}
