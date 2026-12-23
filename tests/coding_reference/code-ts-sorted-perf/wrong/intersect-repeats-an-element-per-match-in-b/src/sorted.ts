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
  const index = firstWhere(list, (element) => compare(element, item) > 0);
  list.splice(index, 0, item);
  return index;
}

/** The first index whose element passes `test`, given that every element from there on passes it too. */
function firstWhere<T>(list: readonly T[], test: (element: T) => boolean): number {
  let low = 0;
  let high = list.length;
  while (low < high) {
    const middle = (low + high) >>> 1;
    if (test(list[middle])) {
      high = middle;
    } else {
      low = middle + 1;
    }
  }
  return low;
}

/** How many elements of the sorted `list` are less than `item` (equal ones are not counted). */
export function rank<T>(list: readonly T[], item: T, compare: Compare<T>): number {
  return firstWhere(list, (element) => compare(element, item) >= 0);
}

/**
 * A new sorted array with one element of each group of equal `items`: the one that came first in `items`.
 * `items` need not be sorted, and is left as it is.
 */
export function uniqueSorted<T>(items: readonly T[], compare: Compare<T>): T[] {
  const sorted = [...items].sort(compare);
  const result: T[] = [];
  for (const item of sorted) {
    // The sort is stable, so the first of a run of equal items is the one that came first in `items`.
    if (result.length === 0 || compare(result[result.length - 1], item) !== 0) {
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
  let start = 0;
  for (const item of a) {
    let next = start;
    // Skip the elements of b that are less than item; equal ones stay for the next equal item of a.
    while (next < b.length) {
      const order = compare(b[next], item);
      if (order < 0) {
        next += 1;
        start = next;
        continue;
      }
      if (order === 0) {
        result.push(item);
        next += 1;
        continue;
      }
      break;
    }
  }
  return result;
}
