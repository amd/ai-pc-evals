// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import { formatCell, resolveColumns } from "../cells.ts";
import type { Column, Row } from "../types.ts";

/** A pipe would end the cell and a line break the row: escape the one, write the other as <br>. */
function escapeCell(text: string): string {
  return text.replaceAll("|", "\\|").replace(/\r\n|\r|\n/g, "<br>");
}

function line(cells: string[]): string {
  return "| " + cells.join(" | ") + " |";
}

/** Rows as a Markdown table: heading, separator, one line per row, each line ending in "\n". */
export function toMarkdown(rows: Row[], columns?: Column[]): string {
  const cols = resolveColumns(rows, columns);
  if (cols.length === 0) return "";
  const out = [line(cols.map((h) => escapeCell(h.title))), line(cols.map(() => "---"))];
  for (const row of rows) {
    out.push(line(cols.map((h) => escapeCell(formatCell(row[h.key], h)))));
  }
  return out.map((l) => l + "\n").join("");
}
