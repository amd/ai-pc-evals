// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import { formatCell, resolveColumns } from "../cells.ts";
import type { Column, Row } from "../types.ts";

/** A field holding a comma, a quote or a line break is quoted, its quotes doubled. */
function quote(text: string): string {
  return /[",\r\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
}

/** Rows as CSV: a heading line, then one line per row, each line ending in "\n". */
export function toCsv(rows: Row[], columns?: Column[]): string {
  const cols = resolveColumns(rows, columns);
  if (cols.length === 0) return "";
  const lines = [cols.map((col) => quote(col.title)).join(",")];
  for (const row of rows) {
    lines.push(cols.map((col) => quote(formatCell(row[col.key], col))).join(","));
  }
  return lines.join("\n") + "\n";
}
