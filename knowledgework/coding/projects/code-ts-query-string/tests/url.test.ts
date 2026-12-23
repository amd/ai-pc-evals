// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { getAll, getParam, withParams } from "../src/url.ts";

test("getParam reads one value", () => {
  assert.equal(getParam("/reports?team=core&page=3#top", "page"), "3");
  assert.equal(getParam("/reports?team=core", "missing"), undefined);
  assert.equal(getParam("/reports", "team"), undefined);
});

test("getAll of an absent key is empty", () => {
  assert.deepEqual(getAll("/reports?team=core", "tag"), []);
});

test("withParams sets, replaces and removes keys", () => {
  assert.equal(withParams("/reports?team=core&page=3", { page: "4" }), "/reports?team=core&page=4");
  assert.equal(withParams("/reports?team=core", { sort: "name" }), "/reports?team=core&sort=name");
  assert.equal(withParams("/reports?team=core&page=3", { page: undefined }), "/reports?team=core");
});

test("withParams keeps the path and the fragment", () => {
  assert.equal(withParams("/reports#totals", { team: "core" }), "/reports?team=core#totals");
  assert.equal(withParams("/reports?team=core#totals", { team: undefined }), "/reports#totals");
});
