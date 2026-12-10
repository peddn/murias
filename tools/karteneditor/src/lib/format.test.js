// @vitest-environment node
import { describe, expect, it } from "vitest";

import { formatDelay } from "./format.js";

describe("formatDelay", () => {
  it.each([
    [0, "sofort"],
    [45, "45 s"],
    [60, "1 min"],
    [300, "5 min"],
    [330, "5 min 30 s"],
    [3600, "1 h"],
    [5400, "1 h 30 min"],
    ["", ""],
    [-1, ""],
    [1.5, ""],
  ])("%s Sekunden", (seconds, text) => {
    expect(formatDelay(seconds)).toBe(text);
  });
});
