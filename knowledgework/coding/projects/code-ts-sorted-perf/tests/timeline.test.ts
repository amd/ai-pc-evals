// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { Timeline } from "../src/timeline.ts";

function plan(...events: [number, string][]): Timeline {
  const timeline = new Timeline();
  for (const [at, title] of events) {
    timeline.add({ at, title });
  }
  return timeline;
}

test("events come out in time order, ties in the order they were added", () => {
  const timeline = plan([30, "review"], [10, "kickoff"], [30, "lunch"], [20, "draft"]);
  assert.deepEqual(timeline.events().map((event) => event.title), ["kickoff", "draft", "review", "lunch"]);
});

test("add returns the position of the new event", () => {
  const timeline = plan([10, "a"], [30, "b"]);
  assert.equal(timeline.add({ at: 20, title: "c" }), 1);
  assert.equal(timeline.add({ at: 30, title: "d" }), 3);
  assert.equal(timeline.add({ at: 0, title: "e" }), 0);
});

test("countBefore counts events strictly before a minute", () => {
  const timeline = plan([10, "a"], [20, "b"], [20, "c"], [40, "d"]);
  assert.equal(timeline.countBefore(20), 1);
  assert.equal(timeline.countBefore(21), 3);
  assert.equal(timeline.countBefore(0), 0);
  assert.equal(timeline.countBefore(99), 4);
});

test("moments keeps the first event added at each minute", () => {
  const timeline = plan([20, "b"], [10, "a"], [20, "c"], [10, "z"]);
  assert.deepEqual(timeline.moments().map((event) => event.title), ["a", "b"]);
});

test("sharedWith keeps this timeline's events at minutes the other one has", () => {
  const mine = plan([10, "a"], [20, "b"], [20, "c"], [30, "d"]);
  const theirs = plan([20, "x"], [20, "y"], [40, "z"]);
  assert.deepEqual(mine.sharedWith(theirs).map((event) => event.title), ["b", "c"]);
  assert.deepEqual(new Timeline().sharedWith(theirs), []);
});

test("events() is a copy", () => {
  const timeline = plan([10, "a"]);
  timeline.events().push({ at: 5, title: "x" });
  assert.equal(timeline.events().length, 1);
});
