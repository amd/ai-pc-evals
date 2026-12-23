// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

export type QueryValue = string | string[];
export type QueryParams = Record<string, QueryValue>;

function decode(text: string): string {
  const spaced = text.replace(/\+/g, " ");
  try {
    return decodeURIComponent(spaced);
  } catch {
    return spaced;
  }
}

/** Reads a query string into an object. The README has the rules. */
export function parse(query: string): QueryParams {
  const params: QueryParams = {};
  const text = query.startsWith("?") ? query.slice(1) : query;
  for (const pair of text.split("&")) {
    const cut = pair.indexOf("=");
    const key = cut < 0 ? pair : pair.slice(0, cut);
    const value = cut < 0 ? "" : pair.slice(cut + 1);
    if (!key || !value) {
      continue;
    }
    const name = decode(key);
    const seen = Object.hasOwn(params, name) ? params[name] : undefined;
    params[name] = seen === undefined ? decode(value) : [...(Array.isArray(seen) ? seen : [seen]), decode(value)];
  }
  return params;
}

/** Writes an object as a query string, without a leading "?". */
export function stringify(params: Record<string, QueryValue | undefined>): string {
  const pairs: string[] = [];
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined) {
      continue;
    }
    const values = Array.isArray(value) ? value : [value];
    for (const one of values) {
      pairs.push(`${encodeURIComponent(key)}=${encodeURIComponent(one)}`);
    }
  }
  return pairs.join("&");
}
