import { LINKS } from "./karten.js";

const LINK_TITLES = {
  "-": "Weg Osten/Westen",
  "|": "Weg Norden/Süden",
  "/": "schräger Weg",
  "\\": "schräger Weg",
  x: "zwei schräge Wege, die sich kreuzen",
  "+": "zwei gerade Wege, die sich kreuzen",
  u: "Weg hoch. Zwischen zwei Räumen derselben Karte: oben d, auf dem Feld dazwischen |, unten u",
  d: "Weg runter. Zwischen zwei Räumen derselben Karte: oben d, auf dem Feld dazwischen |, unten u",
  v: "Einbahnweg nach Süden",
  "^": "Einbahnweg nach Norden",
  "<": "Einbahnweg nach Westen",
  ">": "Einbahnweg nach Osten",
};

/** Werkzeuge für Räume und Übergänge: Kennung, Beschriftung, Erklärung. */
export const NODE_TOOLS = [
  { id: "select", label: "Auswählen", title: "Raum oder Übergang anklicken, um ihn zu bearbeiten" },
  { id: "room", label: "Raum", title: "Raum setzen" },
  { id: "transition", label: "Übergang", title: "Übergang auf eine andere Karte setzen" },
  { id: "erase", label: "Löschen", title: "Entfernt, was auf dem Feld steht" },
];

/** Werkzeuge für Wege. */
export const LINK_TOOLS = [
  {
    id: "auto",
    label: "Weg",
    title: "Weg zwischen zwei Feldern; das Zeichen ergibt sich aus der Lage, schräge Wege wechseln bei jedem Klick",
  },
  ...LINKS.map((symbol) => ({ id: symbol, label: symbol, title: LINK_TITLES[symbol], symbol: true })),
];

/** Das Werkzeug, das eine Vorlage auf Räume überträgt. */
export const TEMPLATE_TOOL = {
  id: "template",
  label: "Übertragen",
  title:
    "Die gewählte Vorlage auf Räume übertragen: Räume nacheinander anklicken. Ihre eigenen Texte werden " +
    "dabei geleert; sie übernehmen alles von der Vorlage.",
};

/** Das Werkzeug, das ein Revier auf Räume malt. */
export const TERRITORY_TOOL = {
  id: "territory",
  label: "Malen",
  title:
    "Das gewählte Revier auf Räume malen: Räume nacheinander anklicken. Mit „(kein Revier)“ nimmt es " +
    "Räumen ihr Revier wieder weg.",
};
