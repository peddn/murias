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

/** Die Werkzeuge der Leiste: Kennung, Beschriftung, Erklärung. */
export const TOOLS = [
  { id: "select", label: "Auswählen", title: "Raum oder Übergang anklicken, um ihn zu bearbeiten" },
  { id: "room", label: "Raum", title: "Raum setzen" },
  { id: "transition", label: "Übergang", title: "Übergang auf eine andere Karte setzen" },
  {
    id: "auto",
    label: "Weg",
    title:
      "Weg zwischen zwei Feldern; das Zeichen ergibt sich aus der Lage, schräge Wege wechseln bei jedem Klick",
  },
  ...LINKS.map((symbol) => ({ id: symbol, label: symbol, title: LINK_TITLES[symbol], symbol: true })),
  { id: "erase", label: "Löschen", title: "Entfernt, was auf dem Feld steht" },
];
