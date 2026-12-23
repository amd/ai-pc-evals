// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

/**
 * Helpers for arrays kept sorted by a comparison function.
 *
 * `compare(a, b)` is negative when `a` sorts before `b`, zero when they are equal and positive when `a`
 * sorts after `b`; only the sign matters. Every list passed in must already be sorted by the same `compare`.
 */
export type Compare<T> = (a: T, b: T) => number;

/**
 * Inserts `item` into the sorted `list`, after every element equal to it, and returns the index it went to.
 * This is the one function that changes the list it is given.
 */
export function insertSorted<T>(list: T[], item: T, compare: Compare<T>): number {
  let index = 0;
  while (index < list.length && compare(list[index], item) <= 0) {
    index += 1;
  }
  list.splice(index, 0, item);
  return index;
}

/** How many elements of the sorted `list` are less than `item` (equal ones are not counted). */
export function rank<T>(list: readonly T[], item: T, compare: Compare<T>): number {
  let count = 0;
  while (count < list.length && compare(list[count], item) < 0) {
    count += 1;
  }
  return count;
}

/**
 * A new sorted array with one element of each group of equal `items`: the one that came first in `items`.
 * `items` need not be sorted, and is left as it is.
 */
export function uniqueSorted<T>(items: readonly T[], compare: Compare<T>): T[] {
  const sorted = [...items].sort(compare);
  const result: T[] = [];
  for (const item of sorted) {
    if (!result.some((kept) => compare(kept, item) === 0)) {
      result.push(item);
    }
  }
  return result;
}

/**
 * The elements of the sorted `a` that have an equal element in the sorted `b`, in `a`'s order. Each element
 * of `a` appears at most once, however many equal elements `b` has; equal elements of `a` all appear.
 */
export function intersectSorted<T>(a: readonly T[], b: readonly T[], compare: Compare<T>): T[] {
  const result: T[] = [];
  for (const item of a) {
    for (const other of b) {
      if (compare(item, other) === 0) {
        result.push(item);
        break;
      }
    }
  }
  return result;
}
