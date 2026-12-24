// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { toText } from "../src/export/text.ts";

test("columns are as wide as their widest text, two spaces apart", () => {
  const rows = [
    { host: "build-01", load: 0.5, up: 12 },
    { host: "db", load: 2.25, up: 3 },
  ];
  const columns = [{ key: "host", title: "Host" }, { key: "load", title: "Load", decimals: 1 }, { key: "up" }];
  assert.equal(
    toText(rows, columns),
    "Host      Load  up\n" +
      "--------  ----  --\n" +
      "build-01  0.5   12\n" +
      "db        2.3   3\n",
  );
});

test("trailing spaces are cut and line breaks become spaces", () => {
  const rows = [{ a: "x", b: "" }, { a: "long\nvalue", b: "y" }];
  assert.equal(toText(rows), "a           b\n----------  -\nx\nlong value  y\n");
});

test("no rows and no columns is empty", () => {
  assert.equal(toText([]), "");
});
