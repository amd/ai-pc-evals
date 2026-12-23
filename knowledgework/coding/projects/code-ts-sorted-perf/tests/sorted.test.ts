// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { insertSorted, intersectSorted, rank, uniqueSorted } from "../src/sorted.ts";

const numbers = (a: number, b: number) => a - b;

interface Entry {
  key: number;
  name: string;
}

const byKey = (a: Entry, b: Entry) => a.key - b.key;

test("insertSorted keeps the list sorted and returns the index", () => {
  const list = [1, 3, 5];
  assert.equal(insertSorted(list, 4, numbers), 2);
  assert.deepEqual(list, [1, 3, 4, 5]);
  assert.equal(insertSorted(list, 0, numbers), 0);
  assert.equal(insertSorted(list, 9, numbers), 5);
  assert.deepEqual(list, [0, 1, 3, 4, 5, 9]);
});

test("insertSorted puts an item after the elements equal to it", () => {
  const list: Entry[] = [{ key: 1, name: "a" }, { key: 2, name: "b" }, { key: 2, name: "c" }, { key: 3, name: "d" }];
  assert.equal(insertSorted(list, { key: 2, name: "new" }, byKey), 3);
  assert.deepEqual(list.map((entry) => entry.name), ["a", "b", "c", "new", "d"]);
});

test("insertSorted into an empty list", () => {
  const list: number[] = [];
  assert.equal(insertSorted(list, 7, numbers), 0);
  assert.deepEqual(list, [7]);
});

test("rank counts the elements less than the item", () => {
  assert.equal(rank([1, 2, 2, 2, 5], 2, numbers), 1);
  assert.equal(rank([1, 2, 2, 2, 5], 3, numbers), 4);
  assert.equal(rank([1, 2, 5], 0, numbers), 0);
  assert.equal(rank([1, 2, 5], 9, numbers), 3);
  assert.equal(rank([], 1, numbers), 0);
});

test("uniqueSorted keeps the first of equal items", () => {
  const items: Entry[] = [{ key: 3, name: "a" }, { key: 1, name: "b" }, { key: 3, name: "c" }, { key: 1, name: "d" }];
  assert.deepEqual(uniqueSorted(items, byKey).map((entry) => entry.name), ["b", "a"]);
  assert.deepEqual(items.map((entry) => entry.name), ["a", "b", "c", "d"]);
  assert.deepEqual(uniqueSorted([], numbers), []);
});

test("intersectSorted keeps a's elements that b has", () => {
  assert.deepEqual(intersectSorted([1, 2, 3, 4], [2, 4, 6], numbers), [2, 4]);
  assert.deepEqual(intersectSorted([1, 2], [3, 4], numbers), []);
  assert.deepEqual(intersectSorted([], [1], numbers), []);
  assert.deepEqual(intersectSorted([1], [], numbers), []);
});

test("intersectSorted takes the elements from a", () => {
  const a: Entry[] = [{ key: 1, name: "a1" }, { key: 2, name: "a2" }];
  const b: Entry[] = [{ key: 2, name: "b2" }];
  assert.deepEqual(intersectSorted(a, b, byKey).map((entry) => entry.name), ["a2"]);
});
