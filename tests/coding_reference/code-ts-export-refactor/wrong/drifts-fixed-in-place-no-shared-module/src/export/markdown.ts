// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { Cell, Column, Row } from "../types.ts";

interface Heading {
  key: string;
  title: string;
  decimals?: number;
}

function headings(rows: Row[], columns?: Column[]): Heading[] {
  if (columns !== undefined) {
    return columns.map((c) => ({ key: c.key, title: c.title ?? c.key, decimals: c.decimals }));
  }
  const seen: string[] = [];
  for (const row of rows) {
    for (const key in row) {
      if (!seen.includes(key)) seen.push(key);
    }
  }
  return seen.map((key) => ({ key, title: key }));
}

function show(value: Cell, decimals?: number): string {
  if (value == null) return "";
  if (value === true) return "yes";
  if (value === false) return "no";
  if (value instanceof Date) {
    const month = String(value.getUTCMonth() + 1).padStart(2, "0");
    const day = String(value.getUTCDate()).padStart(2, "0");
    return `${value.getUTCFullYear()}-${month}-${day}`;
  }
  if (typeof value === "number") {
    if (decimals === undefined) return String(value);
    const fixed = value.toFixed(decimals);
    return Number(fixed) === 0 ? fixed.replace("-", "") : fixed;
  }
  return value;
}

/** A pipe would end the cell and a line break the row: escape the one, write the other as <br>. */
function escapeCell(text: string): string {
  return text.replaceAll("|", "\\|").replace(/\r\n|\r|\n/g, "<br>");
}

function line(cells: string[]): string {
  return "| " + cells.join(" | ") + " |";
}

/** Rows as a Markdown table: heading, separator, one line per row, each line ending in "\n". */
export function toMarkdown(rows: Row[], columns?: Column[]): string {
  const cols = headings(rows, columns);
  if (cols.length === 0) return "";
  const out = [line(cols.map((h) => escapeCell(h.title))), line(cols.map(() => "---"))];
  for (const row of rows) {
    out.push(line(cols.map((h) => escapeCell(show(row[h.key], h.decimals)))));
  }
  return out.map((l) => l + "\n").join("");
}
