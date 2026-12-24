// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { Command } from "./commands.ts";
import type { Doc } from "./model.ts";

/** How many undo steps a history keeps unless it is told otherwise. */
export const DEFAULT_LIMIT = 100;

export class HistoryError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "HistoryError";
  }
}

export interface HistoryOptions {
  /** The most undo steps to keep; older ones are forgotten. A whole number of at least 1. */
  limit?: number;
}

/** Runs commands against a document and remembers them so they can be undone and redone. */
export class History {
  readonly doc: Doc;
  readonly limit: number;
  private undoStack: Command[] = [];
  private redoStack: Command[] = [];

  constructor(doc: Doc, options: HistoryOptions = {}) {
    const limit = options.limit ?? DEFAULT_LIMIT;
    if (!Number.isInteger(limit) || limit < 1) {
      throw new HistoryError(`limit must be a whole number of at least 1, got ${limit}`);
    }
    this.doc = doc;
    this.limit = limit;
  }

  /** Applies `command` and records it as one undo step. Nothing is recorded if it throws. */
  execute(command: Command): void {
    command.apply(this.doc);
    this.record(command);
  }

  /** Reverts the newest undo step; false when there is none. */
  undo(): boolean {
    const command = this.undoStack.pop();
    if (!command) {
      return false;
    }
    command.revert(this.doc);
    this.redoStack.push(command);
    return true;
  }

  /** Applies again the step undone last; false when there is none. */
  redo(): boolean {
    const command = this.redoStack.pop();
    if (!command) {
      return false;
    }
    command.apply(this.doc);
    this.undoStack.push(command);
    return true;
  }

  get canUndo(): boolean {
    return this.undoStack.length > 0;
  }

  get canRedo(): boolean {
    return this.redoStack.length > 0;
  }

  get undoDepth(): number {
    return this.undoStack.length;
  }

  get redoDepth(): number {
    return this.redoStack.length;
  }

  /** The labels of the undo steps, oldest first. */
  labels(): string[] {
    return this.undoStack.map((command) => command.label);
  }

  private record(command: Command): void {
    this.undoStack.push(command);
    this.redoStack = [];
    if (this.undoStack.length > this.limit) {
      this.undoStack.splice(0, this.undoStack.length - this.limit);
    }
  }
}
