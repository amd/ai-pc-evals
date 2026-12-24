// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { Doc } from "../src/model.ts";

test("lines can be inserted, replaced and removed", () => {
  const doc = new Doc("Plan", ["one", "three"]);
  doc.insertLine(1, "two");
  doc.insertLine(3, "four");
  assert.equal(doc.replaceLine(0, "ONE"), "one");
  assert.equal(doc.removeLine(2), "three");
  assert.deepEqual(doc.snapshot(), { title: "Plan", lines: ["ONE", "two", "four"] });
});

test("a line that does not exist is a RangeError", () => {
  const doc = new Doc("Plan", ["one"]);
  assert.throws(() => doc.insertLine(3, "x"), RangeError);
  assert.throws(() => doc.removeLine(1), RangeError);
  assert.throws(() => doc.replaceLine(-1, "x"), RangeError);
  assert.deepEqual(doc.lines, ["one"]);
});

test("a snapshot does not follow later edits", () => {
  const doc = new Doc("Plan", ["one"]);
  const before = doc.snapshot();
  doc.insertLine(0, "zero");
  doc.title = "Changed";
  assert.deepEqual(before, { title: "Plan", lines: ["one"] });
});
