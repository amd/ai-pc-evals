// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { EventBus } from "./bus.ts";
import type { EventMap, Unsubscribe } from "./types.ts";

/**
 * Writes a line to `sink` for every one of `events` emitted on `bus`: the event name, a space and
 * the payload as JSON. Returns the function that detaches the logger.
 */
export function attachLogger<Events extends EventMap>(
  bus: EventBus<Events>,
  sink: (line: string) => void,
  events: (keyof Events & string)[],
): Unsubscribe {
  const detach = events.map((event) =>
    bus.on(event, (payload) => {
      sink(`${event} ${JSON.stringify(payload)}`);
    }),
  );
  return () => {
    for (const one of detach) {
      one();
    }
  };
}
