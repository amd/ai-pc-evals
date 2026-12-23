// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { EventMap, Listener, Unsubscribe } from "./types.ts";

interface Registration {
  listener: Listener<any>;
}

/** A synchronous event bus. The README describes how it behaves. */
export class EventBus<Events extends EventMap> {
  private registrations = new Map<string, Registration[]>();

  /** Registers `listener` for `event` and returns the function that removes this registration. */
  on<K extends keyof Events & string>(event: K, listener: Listener<Events[K]>): Unsubscribe {
    const registration: Registration = { listener };
    const list = this.registrations.get(event) ?? [];
    this.registrations.set(event, list);
    list.push(registration);
    return () => {
      const at = list.indexOf(registration);
      if (at >= 0) {
        list.splice(at, 1);
      }
    };
  }

  /** Calls the listeners of `event` with `payload` and returns how many were called. */
  emit<K extends keyof Events & string>(event: K, payload: Events[K]): number {
    const list = this.registrations.get(event);
    if (!list) {
      return 0;
    }
    let called = 0;
    for (let i = 0; i < list.length; i++) {
      list[i].listener(payload);
      called++;
    }
    return called;
  }

  /** How many registrations `event` has, or with no argument how many the bus has in all. */
  listenerCount(event?: keyof Events & string): number {
    if (event !== undefined) {
      return this.registrations.get(event)?.length ?? 0;
    }
    let total = 0;
    for (const list of this.registrations.values()) {
      total += list.length;
    }
    return total;
  }
}
