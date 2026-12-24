// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { toMarkdown } from "../src/export/markdown.ts";

test("a heading, a separator and one line per row", () => {
  const rows = [
    { team: "core", open: 4, ratio: 0.125 },
    { team: "web", open: 11, ratio: 0.5 },
  ];
  const columns = [{ key: "team", title: "Team" }, { key: "open" }, { key: "ratio", title: "Ratio", decimals: 2 }];
  assert.equal(
    toMarkdown(rows, columns),
    "| Team | open | Ratio |\n| --- | --- | --- |\n| core | 4 | 0.13 |\n| web | 11 | 0.50 |\n",
  );
});

test("pipes are escaped and line breaks written as <br>", () => {
  const rows = [{ note: "a|b", more: "one\ntwo" }];
  assert.equal(
    toMarkdown(rows, [{ key: "note", title: "x|y" }, { key: "more" }]),
    "| x\\|y | more |\n| --- | --- |\n| a\\|b | one<br>two |\n",
  );
});

test("without columns, every key in order of first appearance", () => {
  const rows = [{ team: "core" }, { owner: "sam", team: "web" }];
  assert.equal(toMarkdown(rows), "| team | owner |\n| --- | --- |\n| core |  |\n| web | sam |\n");
});
