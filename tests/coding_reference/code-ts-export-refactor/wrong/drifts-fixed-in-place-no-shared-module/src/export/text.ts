// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { Cell, Column, Row } from "../types.ts";

function pickColumns(rows: Row[], columns?: Column[]): Column[] {
  if (columns) return columns;
  const keys: string[] = [];
  for (const row of rows) {
    for (const key of Object.keys(row)) if (!keys.includes(key)) keys.push(key);
  }
  return keys.map((key) => ({ key }));
}

function render(value: Cell, column: Column): string {
  if (value === null || value === undefined) return "";
  switch (typeof value) {
    case "boolean":
      return value ? "yes" : "no";
    case "number": {
      if (column.decimals === undefined) return String(value);
      const fixed = value.toFixed(column.decimals);
      return Number(fixed) === 0 ? fixed.replace("-", "") : fixed;
    }
    case "string":
      return value;
  }
  // A Date: the UTC calendar day.
  return value.toISOString().slice(0, 10);
}

/** A line break inside a cell would break the alignment: it is written as a space. */
function flatten(text: string): string {
  return text.replace(/\r\n|\r|\n/g, " ");
}

/**
 * Rows as aligned plain text: the titles, a line of dashes under each, then one line per row. Each
 * column is as wide as its widest text, columns are two spaces apart, and trailing spaces are cut.
 */
export function toText(rows: Row[], columns?: Column[]): string {
  const cols = pickColumns(rows, columns);
  if (cols.length === 0) return "";
  const titles = cols.map((col) => flatten(col.title ?? col.key));
  const body = rows.map((row) => cols.map((col) => flatten(render(row[col.key], col))));
  const widths = titles.map((title, i) => Math.max(title.length, ...body.map((cells) => cells[i].length)));
  const lines = [titles, widths.map((w) => "-".repeat(w)), ...body];
  return lines
    .map((cells) => cells.map((cell, i) => cell.padEnd(widths[i])).join("  ").trimEnd() + "\n")
    .join("");
}
