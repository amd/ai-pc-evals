// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import { insertSorted, intersectSorted, rank, uniqueSorted } from "./sorted.ts";
import type { Compare } from "./sorted.ts";

export interface TimelineEvent {
  /** Minutes since the start of the plan. */
  at: number;
  title: string;
}

const byTime: Compare<TimelineEvent> = (a, b) => a.at - b.at;

/** The events of one plan, in time order; events at the same time keep the order they were added in. */
export class Timeline {
  readonly #events: TimelineEvent[] = [];

  /** Adds an event and returns its position. */
  add(event: TimelineEvent): number {
    return insertSorted(this.#events, event, byTime);
  }

  /** Every event, in time order. */
  events(): TimelineEvent[] {
    return [...this.#events];
  }

  /** How many events happen before minute `at`. */
  countBefore(at: number): number {
    return rank(this.#events, { at, title: "" }, byTime);
  }

  /** One event per minute that has any: the first one added at that minute. */
  moments(): TimelineEvent[] {
    return uniqueSorted(this.#events, byTime);
  }

  /** The events of this timeline at minutes when `other` has an event too. */
  sharedWith(other: Timeline): TimelineEvent[] {
    return intersectSorted(this.#events, other.#events, byTime);
  }
}
