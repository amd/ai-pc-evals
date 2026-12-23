// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { Cell, Column, Row } from "../types.ts";

function columnsFor(rows: Row[], columns?: Column[]): Column[] {
  if (columns) return columns;
  const keys = new Set<string>();
  for (const row of rows) {
    for (const key of Object.keys(row)) keys.add(key);
  }
  return [...keys].sort().map((key) => ({ key }));
}

function formatValue(value: Cell, column: Column): string {
  if (value === null || value === undefined) return "";
  if (typeof value === "boolean") return String(value);
  if (typeof value === "number") {
    if (column.decimals === undefined) return String(value);
    const fixed = value.toFixed(column.decimals);
    // -0.004 with two decimals is "-0.00": drop the sign of a zero.
    return /^-0(\.0+)?$/.test(fixed) ? fixed.slice(1) : fixed;
  }
  if (value instanceof Date) {
    const pad = (n: number) => String(n).padStart(2, "0");
    return `${value.getUTCFullYear()}-${pad(value.getUTCMonth() + 1)}-${pad(value.getUTCDate())}`;
  }
  return value;
}

/** A field holding a comma, a quote or a line break is quoted, its quotes doubled. */
function quote(text: string): string {
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

/** Rows as CSV: a heading line, then one line per row, each line ending in "\n". */
export function toCsv(rows: Row[], columns?: Column[]): string {
  const cols = columnsFor(rows, columns);
  if (cols.length === 0) return "";
  const lines = [cols.map((col) => quote(col.title ?? col.key)).join(",")];
  for (const row of rows) {
    lines.push(cols.map((col) => quote(formatValue(row[col.key], col))).join(","));
  }
  return lines.join("\n") + "\n";
}
