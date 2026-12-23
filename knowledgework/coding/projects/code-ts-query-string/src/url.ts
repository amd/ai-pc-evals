// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import { parse, stringify } from "./query.ts";
import type { QueryValue } from "./query.ts";

interface UrlParts {
  path: string;
  query: string;
  fragment: string;
}

function split(url: string): UrlParts {
  const hash = url.indexOf("#");
  const fragment = hash < 0 ? "" : url.slice(hash);
  const rest = hash < 0 ? url : url.slice(0, hash);
  const mark = rest.indexOf("?");
  return {
    path: mark < 0 ? rest : rest.slice(0, mark),
    query: mark < 0 ? "" : rest.slice(mark + 1),
    fragment,
  };
}

/** Every value of `name` in the URL's query. */
export function getAll(url: string, name: string): string[] {
  const params = parse(split(url).query);
  if (!Object.hasOwn(params, name)) {
    return [];
  }
  const value = params[name];
  return Array.isArray(value) ? value : [value];
}

/** The first value of `name` in the URL's query, or undefined. */
export function getParam(url: string, name: string): string | undefined {
  return getAll(url, name)[0];
}

/** The URL with `changes` applied to its query; `undefined` removes a key. */
export function withParams(url: string, changes: Record<string, QueryValue | undefined>): string {
  const parts = split(url);
  const merged: Record<string, QueryValue | undefined> = { ...parse(parts.query), ...changes };
  const query = stringify(merged);
  return parts.path + (query ? `?${query}` : "") + parts.fragment;
}
