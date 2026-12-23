// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { toCsv } from "../src/export/csv.ts";

const columns = [
  { key: "sku", title: "SKU" },
  { key: "name" },
  { key: "price", title: "Price", decimals: 2 },
];

test("a heading line, then one line per row", () => {
  const rows = [
    { sku: "A-1", name: "Bolt", price: 0.25 },
    { sku: "B-7", name: "Bracket", price: 12 },
  ];
  assert.equal(toCsv(rows, columns), "SKU,name,Price\nA-1,Bolt,0.25\nB-7,Bracket,12.00\n");
});

test("only the given columns, in their order", () => {
  const rows = [{ name: "Bolt", sku: "A-1", stock: 40 }];
  assert.equal(toCsv(rows, [{ key: "name" }, { key: "sku" }]), "name,sku\nBolt,A-1\n");
});

test("fields with commas, quotes or line breaks are quoted", () => {
  const rows = [{ sku: "C-2", name: 'Hinge, 3" brass', price: 4.5 }, { sku: "D-4", name: "two\nlines", price: 1 }];
  assert.equal(
    toCsv(rows, columns),
    'SKU,name,Price\nC-2,"Hinge, 3"" brass",4.50\nD-4,"two\nlines",1.00\n',
  );
});

test("a column without decimals writes the number as it is", () => {
  assert.equal(toCsv([{ qty: 3 }, { qty: 2.5 }], [{ key: "qty" }]), "qty\n3\n2.5\n");
});

test("no rows and no columns is empty", () => {
  assert.equal(toCsv([]), "");
});
