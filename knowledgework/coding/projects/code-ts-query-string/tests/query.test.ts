// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { parse, stringify } from "../src/query.ts";

test("parse reads simple pairs", () => {
  assert.deepEqual(parse("page=2&sort=name"), { page: "2", sort: "name" });
  assert.deepEqual(parse("?page=2"), { page: "2" });
});

test("parse splits a pair at the first equals sign", () => {
  assert.deepEqual(parse("expr=a=b"), { expr: "a=b" });
});

test("parse percent-decodes keys and values", () => {
  assert.deepEqual(parse("full%20name=Ada%20Lovelace&q=caf%C3%A9"), { "full name": "Ada Lovelace", q: "café" });
});

test("parse keeps text with a malformed escape", () => {
  assert.deepEqual(parse("discount=100%"), { discount: "100%" });
});

test("parse of nothing is an empty object", () => {
  assert.deepEqual(parse(""), {});
  assert.deepEqual(parse("?"), {});
});

test("stringify writes pairs in key order", () => {
  assert.equal(stringify({ page: "2", sort: "name" }), "page=2&sort=name");
});

test("stringify encodes and repeats array keys", () => {
  assert.equal(stringify({ q: "a b&c", tag: ["x", "y"] }), "q=a%20b%26c&tag=x&tag=y");
});

test("stringify skips undefined and keeps empty strings", () => {
  assert.equal(stringify({ a: undefined, b: "", c: [] }), "b=");
});
