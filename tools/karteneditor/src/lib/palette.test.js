// @vitest-environment node
import { describe, expect, it } from "vitest";

import { PALETTE, colorsFor } from "./palette.js";

describe("Farben für gemalte Werte", () => {
  it("gibt jedem Wert eine feste Farbe, nach der Reihenfolge der Namen", () => {
    const colors = colorsFor(["keller", "gang", "keller", ""]);
    expect([...colors.keys()]).toEqual(["gang", "keller"]);
    expect(colors.get("gang")).toBe(PALETTE[0]);
    expect(colors.get("keller")).toBe(PALETTE[1]);
    // dieselben Namen ergeben immer dieselben Farben
    expect(colorsFor(["keller", "gang"]).get("keller")).toBe(PALETTE[1]);
  });

  it("fängt bei vielen Werten wieder von vorn an", () => {
    const names = Array.from({ length: PALETTE.length + 1 }, (_, index) => `r${String(index).padStart(2, "0")}`);
    expect(colorsFor(names).get(names.at(-1))).toBe(PALETTE[0]);
  });
});
