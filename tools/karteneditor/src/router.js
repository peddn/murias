import { createRouter, createWebHistory } from "vue-router";

import MapView from "./views/MapView.vue";

/**
 * Die Adressen des Editors. Bisher gibt es eine Ansicht, die Karte; die
 * Nummer in der Adresse wählt, welche Karte des Projekts gezeigt wird.
 * Weitere Ansichten (etwa für die Wildnis) bekommen hier ihre eigene Adresse.
 */
export const routes = [
  { path: "/", redirect: "/karte/0" },
  { path: "/karte/:index(\\d+)", name: "map", component: MapView, props: true },
  { path: "/:pathMatch(.*)*", redirect: "/karte/0" },
];

export function makeRouter(history = createWebHistory(import.meta.env.BASE_URL)) {
  return createRouter({ history, routes });
}
