// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { insertLine } from "../src/commands.ts";
import { History } from "../src/history.ts";
import { Doc } from "../src/model.ts";
import { deserialize, FormatError, serialize } from "../src/serializer.ts";

test("a session's document survives a round trip", () => {
  const history = new History(new Doc("Plan", ["one", "two"]));
  history.execute(insertLine(2, "three"));
  const restored = deserialize(serialize(history));
  assert.deepEqual(restored.doc.snapshot(), { title: "Plan", lines: ["one", "two", "three"] });
  assert.equal(restored.canUndo, false);
});

test("the text is JSON with the title and the lines", () => {
  const saved = JSON.parse(serialize(new History(new Doc("Plan", ["one"]))));
  assert.equal(saved.title, "Plan");
  assert.deepEqual(saved.lines, ["one"]);
});

test("a version 1 session can be read", () => {
  const history = deserialize('{"version":1,"title":"Old","lines":["a","b"]}');
  assert.deepEqual(history.doc.snapshot(), { title: "Old", lines: ["a", "b"] });
});

test("anything else is a FormatError", () => {
  for (const text of ["", "nope", "[]", "null", '{"version":99,"title":"x","lines":[]}', '{"version":1,"title":7,"lines":[]}', '{"version":1,"title":"x","lines":["a",2]}']) {
    assert.throws(() => deserialize(text), FormatError, text);
  }
});
