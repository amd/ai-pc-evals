// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { insertLine, removeLine, replaceLine, setTitle } from "../src/commands.ts";
import { DEFAULT_LIMIT, History, HistoryError } from "../src/history.ts";
import { Doc } from "../src/model.ts";

test("commands are applied, undone and redone", () => {
  const history = new History(new Doc("Plan", ["one"]));
  history.execute(insertLine(1, "two"));
  history.execute(replaceLine(0, "ONE"));
  history.execute(setTitle("Plan B"));
  history.execute(removeLine(1));
  assert.deepEqual(history.doc.snapshot(), { title: "Plan B", lines: ["ONE"] });
  assert.deepEqual(history.labels(), ["insert line", "replace line", "set title", "remove line"]);
  assert.equal(history.undo(), true);
  assert.equal(history.undo(), true);
  assert.deepEqual(history.doc.snapshot(), { title: "Plan", lines: ["ONE", "two"] });
  assert.equal(history.redo(), true);
  assert.deepEqual(history.doc.snapshot(), { title: "Plan B", lines: ["ONE", "two"] });
  assert.equal(history.undoDepth, 3);
  assert.equal(history.redoDepth, 1);
});

test("undo and redo with nothing to do return false", () => {
  const history = new History(new Doc());
  assert.equal(history.undo(), false);
  assert.equal(history.redo(), false);
  assert.equal(history.canUndo, false);
  assert.equal(history.canRedo, false);
});

test("a new command clears the redo steps", () => {
  const history = new History(new Doc("", ["a"]));
  history.execute(insertLine(1, "b"));
  history.undo();
  assert.equal(history.canRedo, true);
  history.execute(insertLine(1, "c"));
  assert.equal(history.canRedo, false);
  assert.deepEqual(history.doc.lines, ["a", "c"]);
});

test("a command that fails is not recorded", () => {
  const history = new History(new Doc("", ["a"]));
  assert.throws(() => history.execute(removeLine(5)), RangeError);
  assert.equal(history.undoDepth, 0);
  assert.deepEqual(history.doc.lines, ["a"]);
});

test("the oldest steps are forgotten beyond the limit", () => {
  const history = new History(new Doc(), { limit: 3 });
  for (const text of ["a", "b", "c", "d", "e"]) {
    history.execute(insertLine(0, text));
  }
  assert.equal(history.limit, 3);
  assert.equal(history.undoDepth, 3);
  while (history.undo()) {
    // undo everything that is remembered
  }
  assert.deepEqual(history.doc.lines, ["b", "a"]);
});

test("the limit defaults to DEFAULT_LIMIT and must be a positive whole number", () => {
  assert.equal(new History(new Doc()).limit, DEFAULT_LIMIT);
  assert.equal(DEFAULT_LIMIT, 100);
  assert.throws(() => new History(new Doc(), { limit: 0 }), HistoryError);
  assert.throws(() => new History(new Doc(), { limit: 2.5 }), HistoryError);
});
