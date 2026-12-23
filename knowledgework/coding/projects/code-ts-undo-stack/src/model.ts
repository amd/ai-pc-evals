// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

export interface DocState {
  title: string;
  lines: string[];
}

/** The document being edited: a title and a list of lines. */
export class Doc {
  title: string;
  lines: string[];

  constructor(title: string = "", lines: string[] = []) {
    this.title = title;
    this.lines = [...lines];
  }

  /** Inserts `text` so that it becomes line `index`; `index` may be one past the last line. */
  insertLine(index: number, text: string): void {
    if (!Number.isInteger(index) || index < 0 || index > this.lines.length) {
      throw new RangeError(`cannot insert at line ${index} of ${this.lines.length}`);
    }
    this.lines.splice(index, 0, text);
  }

  /** Removes line `index` and returns its text. */
  removeLine(index: number): string {
    this.check(index);
    return this.lines.splice(index, 1)[0];
  }

  /** Replaces line `index` and returns the text it had. */
  replaceLine(index: number, text: string): string {
    this.check(index);
    const before = this.lines[index];
    this.lines[index] = text;
    return before;
  }

  /** A copy of the document's content that later edits do not change. */
  snapshot(): DocState {
    return { title: this.title, lines: [...this.lines] };
  }

  private check(index: number): void {
    if (!Number.isInteger(index) || index < 0 || index >= this.lines.length) {
      throw new RangeError(`no line ${index} in a document of ${this.lines.length}`);
    }
  }
}
