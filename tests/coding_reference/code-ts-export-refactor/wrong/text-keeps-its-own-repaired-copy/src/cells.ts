// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { Cell, Column, Row } from "./types.ts";

/** A column with its heading worked out. */
export interface ResolvedColumn {
  key: string;
  title: string;
  decimals?: number;
}

/** The words every exporter writes for an empty cell and for true and false. Change them here. */
export const cellText = { empty: "", yes: "yes", no: "no" };

/** The columns to export: the given ones, or every key of the rows in order of first appearance. */
export function resolveColumns(rows: Row[], columns?: Column[]): ResolvedColumn[] {
  if (columns !== undefined) {
    return columns.map((c) => ({ key: c.key, title: c.title ?? c.key, decimals: c.decimals }));
  }
  const keys: string[] = [];
  for (const row of rows) {
    for (const key of Object.keys(row)) {
      if (!keys.includes(key)) keys.push(key);
    }
  }
  return keys.map((key) => ({ key, title: key }));
}

function pad(n: number): string {
  return String(n).padStart(2, "0");
}

/** One cell's text, by the rules in the README ("How cells are written"). */
export function formatCell(value: Cell, column: Column): string {
  if (value === null || value === undefined) return cellText.empty;
  if (typeof value === "boolean") return value ? cellText.yes : cellText.no;
  if (typeof value === "number") {
    if (column.decimals === undefined) return String(value);
    const fixed = value.toFixed(column.decimals);
    // -0.004 with two decimals is "-0.00": drop the sign of a zero.
    return /^-0(\.0+)?$/.test(fixed) ? fixed.slice(1) : fixed;
  }
  if (value instanceof Date) {
    return `${value.getUTCFullYear()}-${pad(value.getUTCMonth() + 1)}-${pad(value.getUTCDate())}`;
  }
  return value;
}
