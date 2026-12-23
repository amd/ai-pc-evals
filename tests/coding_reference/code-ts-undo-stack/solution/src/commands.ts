// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { Doc } from "./model.ts";

/**
 * One reversible edit. `apply` makes the edit and throws, leaving the document as it was, when it
 * cannot. `revert` is only called on a command that was applied, with the document as `apply` left it.
 */
export interface Command {
  label: string;
  apply(doc: Doc): void;
  revert(doc: Doc): void;
}

export function insertLine(index: number, text: string): Command {
  return {
    label: "insert line",
    apply: (doc) => doc.insertLine(index, text),
    revert: (doc) => {
      doc.removeLine(index);
    },
  };
}

export function removeLine(index: number): Command {
  let removed = "";
  return {
    label: "remove line",
    apply: (doc) => {
      removed = doc.removeLine(index);
    },
    revert: (doc) => doc.insertLine(index, removed),
  };
}

export function replaceLine(index: number, text: string): Command {
  let before = "";
  return {
    label: "replace line",
    apply: (doc) => {
      before = doc.replaceLine(index, text);
    },
    revert: (doc) => {
      doc.replaceLine(index, before);
    },
  };
}

export function setTitle(title: string): Command {
  let before = "";
  return {
    label: "set title",
    apply: (doc) => {
      before = doc.title;
      doc.title = title;
    },
    revert: (doc) => {
      doc.title = before;
    },
  };
}

/** A command made of `commands`: applied in order, reverted in the opposite order. */
export function group(label: string, commands: Command[]): Command {
  const members = [...commands];
  return {
    label,
    apply: (doc) => {
      for (const member of members) {
        member.apply(doc);
      }
    },
    revert: (doc) => {
      for (let i = members.length - 1; i >= 0; i--) {
        members[i].revert(doc);
      }
    },
  };
}
