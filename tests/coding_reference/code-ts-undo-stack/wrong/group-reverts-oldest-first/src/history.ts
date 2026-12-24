// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import { group } from "./commands.ts";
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
  private open = 0; // transactions running, nested ones included
  private pending: Command[] = []; // executed in the running transaction, oldest first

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
    if (this.open > 0) {
      this.pending.push(command);
    } else {
      this.record(command);
    }
  }

  /** Runs `fn`; the commands it executes become one undo step, or none at all if it throws. */
  transaction<T>(fn: () => T, label: string = "transaction"): T {
    const mark = this.pending.length;
    this.open++;
    try {
      return fn();
    } catch (error) {
      while (this.pending.length > mark) {
        (this.pending.pop() as Command).revert(this.doc);
      }
      throw error;
    } finally {
      this.open--;
      if (this.open === 0 && this.pending.length > 0) {
        const step = group(label, this.pending);
        this.pending = [];
        this.record(step);
      }
    }
  }

  /** Reverts the newest undo step; false when there is none. */
  undo(): boolean {
    this.notInTransaction("undo");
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
    this.notInTransaction("redo");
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

  private notInTransaction(what: string): void {
    if (this.open > 0) {
      throw new HistoryError(`cannot ${what} while a transaction is running`);
    }
  }

  private record(command: Command): void {
    this.undoStack.push(command);
    this.redoStack = [];
    if (this.undoStack.length > this.limit) {
      this.undoStack.splice(0, this.undoStack.length - this.limit);
    }
  }
}
