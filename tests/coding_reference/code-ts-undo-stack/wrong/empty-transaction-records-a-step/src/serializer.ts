// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import { DEFAULT_LIMIT, History } from "./history.ts";
import { Doc } from "./model.ts";

export class FormatError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "FormatError";
  }
}

/** Writes an editing session as JSON text. The README has the format. */
export function serialize(history: History): string {
  const { title, lines } = history.doc.snapshot();
  return JSON.stringify({ version: 2, title, lines, history: { limit: history.limit } });
}

/** Reads a session written by `serialize`. Throws FormatError for anything else. */
export function deserialize(text: string): History {
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    throw new FormatError("not JSON");
  }
  if (typeof data !== "object" || data === null || Array.isArray(data)) {
    throw new FormatError("a session is a JSON object");
  }
  const session = data as Record<string, unknown>;
  if (session.version !== 1 && session.version !== 2) {
    throw new FormatError(`unknown version ${String(session.version)}`);
  }
  if (typeof session.title !== "string") {
    throw new FormatError("title must be a string");
  }
  const lines = session.lines;
  if (!Array.isArray(lines) || !lines.every((line) => typeof line === "string")) {
    throw new FormatError("lines must be a list of strings");
  }
  let limit = DEFAULT_LIMIT;
  if (session.version === 2) {
    const saved = session.history;
    if (typeof saved !== "object" || saved === null || Array.isArray(saved)) {
      throw new FormatError("history must be an object");
    }
    const value = (saved as Record<string, unknown>).limit;
    if (typeof value !== "number" || !Number.isInteger(value) || value < 1) {
      throw new FormatError("history.limit must be a whole number of at least 1");
    }
    limit = value;
  }
  return new History(new Doc(session.title, lines as string[]), { limit });
}
