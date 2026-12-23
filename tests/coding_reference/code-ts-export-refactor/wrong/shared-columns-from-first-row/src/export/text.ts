// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import { formatCell, resolveColumns } from "../cells.ts";
import type { Column, Row } from "../types.ts";

/** A line break inside a cell would break the alignment: it is written as a space. */
function flatten(text: string): string {
  return text.replace(/\r\n|\r|\n/g, " ");
}

/**
 * Rows as aligned plain text: the titles, a line of dashes under each, then one line per row. Each
 * column is as wide as its widest text, columns are two spaces apart, and trailing spaces are cut.
 */
export function toText(rows: Row[], columns?: Column[]): string {
  const cols = resolveColumns(rows, columns);
  if (cols.length === 0) return "";
  const titles = cols.map((col) => flatten(col.title));
  const body = rows.map((row) => cols.map((col) => flatten(formatCell(row[col.key], col))));
  const widths = titles.map((title, i) => Math.max(title.length, ...body.map((cells) => cells[i].length)));
  const lines = [titles, widths.map((w) => "-".repeat(w)), ...body];
  return lines
    .map((cells) => cells.map((cell, i) => cell.padEnd(widths[i])).join("  ").trimEnd() + "\n")
    .join("");
}
