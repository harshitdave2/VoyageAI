import { describe, it, expect } from "vitest";
import {
  reschedule,
  split,
  tripDay,
  schedule,
} from "@/components/companion/journey";
const a = {
  day: 1,
  key: "a",
  time: "09:00",
  minutes: 60,
  paise: 100,
  title: "Museum",
};
const b = { ...a, key: "b", time: "09:30" };
describe("Companion", () => {
  it("rounds equal shares without losing paise", () =>
    expect(
      split(
        [{ day: 1, payer: 1, paise: 101, category: "Food", label: "Tea" }],
        3,
      ),
    ).toEqual([67, -34, -33]));
  it("keeps finished stops and resolves overlaps", () =>
    expect(reschedule([a, b], 1, 0, ["a"])).toEqual([{ ...b, time: "10:00" }]));
  it("rejects midnight spill", () =>
    expect(reschedule([{ ...a, time: "23:00" }], 1, 30, [])).toBeNull());
  it("moves a stop only once", () =>
    expect(schedule([a], [{ ...a, day: 2 }])).toEqual([{ ...a, day: 2 }]));
  it("selects today across years", () =>
    expect(tripDay("2026-12-31", "2027-01-01", 3)).toBe(2));
});
