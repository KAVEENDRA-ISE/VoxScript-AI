import test from "node:test";
import assert from "node:assert/strict";
import {historyRows} from "../src/history.mjs";

process.env.TZ = "Asia/Kolkata";
const notes = [
  {title: "Beta", content: "नमस्ते", seconds: 0, created: "2026-12-09T19:00:00Z"},
  {title: "Alpha", content: "नमस्ते", seconds: 8, created: "2026-12-09T18:00:00Z"},
];
test("sorts by date, duration and title without changing the input", () => {
  const before = structuredClone(notes);
  for (const [order, first] of Object.entries({
    oldest: "Alpha", newest: "Beta", title: "Alpha", longest: "Alpha", shortest: "Beta",
  })) assert.equal(historyRows(notes, "", "", order)[0].title, first);
  assert.deepEqual(notes, before);
});
test("combines mixed-language search with local calendar dates", () => {
  assert.deepEqual(historyRows(notes, "नमस्ते", "2026-12-10"), [notes[0]]);
  assert.deepEqual(historyRows(notes, " BETA ", "2026-12-09"), []);
  assert.deepEqual(historyRows(notes, " alpha "), [notes[1]]);
});
test("empty history and reset defaults", () => {
  assert.deepEqual(historyRows([], ""), []);
  assert.deepEqual(historyRows([...notes].reverse(), ""), notes);
});
