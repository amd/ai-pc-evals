// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import type { EventMap, Listener, Unsubscribe, WildcardListener } from "./types.ts";

const WILDCARD = "*";

interface Registration {
  listener: (...args: any[]) => void;
  once: boolean;
  active: boolean;
}

/** A synchronous event bus. The README describes how it behaves. */
export class EventBus<Events extends EventMap> {
  private registrations = new Map<string, Registration[]>();

  /** Registers `listener` for `event` and returns the function that removes this registration. */
  on(event: "*", listener: WildcardListener<Events>): Unsubscribe;
  on<K extends keyof Events & string>(event: K, listener: Listener<Events[K]>): Unsubscribe;
  on(event: string, listener: (...args: any[]) => void): Unsubscribe {
    return this.add(event, listener, false);
  }

  /** Like `on`, for a listener that is removed just before its first call. */
  once(event: "*", listener: WildcardListener<Events>): Unsubscribe;
  once<K extends keyof Events & string>(event: K, listener: Listener<Events[K]>): Unsubscribe;
  once(event: string, listener: (...args: any[]) => void): Unsubscribe {
    return this.add(event, listener, true);
  }

  /** Removes the oldest registration of `listener` for `event`; false when there is none. */
  off(event: "*", listener: WildcardListener<Events>): boolean;
  off<K extends keyof Events & string>(event: K, listener: Listener<Events[K]>): boolean;
  off(event: string, listener: (...args: any[]) => void): boolean {
    const found = this.registrations.get(event)?.find((one) => one.listener === listener);
    return found ? this.remove(event, found) : false;
  }

  /** Calls the listeners of `event`, then the wildcard listeners, and returns how many were called. */
  emit<K extends keyof Events & string>(event: K, payload: Events[K]): number {
    if (event === WILDCARD) {
      throw new TypeError('"*" is not an event: it cannot be emitted');
    }
    // Copies: what listeners add from here on is for the next emit.
    const own = [...(this.registrations.get(event) ?? [])];
    const wildcard = [...(this.registrations.get(WILDCARD) ?? [])];
    let called = 0;
    for (const registration of own) {
      if (registration.active) {
        called++;
        registration.listener(payload);
        if (registration.once) {
          this.remove(event, registration);
        }
      }
    }
    for (const registration of wildcard) {
      if (registration.active) {
        called++;
        registration.listener(event, payload);
        if (registration.once) {
          this.remove(WILDCARD, registration);
        }
      }
    }
    return called;
  }

  /** How many registrations `event` has, or with no argument how many the bus has in all. */
  listenerCount(event?: (keyof Events & string) | "*"): number {
    if (event !== undefined) {
      return this.registrations.get(event)?.length ?? 0;
    }
    let total = 0;
    for (const list of this.registrations.values()) {
      total += list.length;
    }
    return total;
  }

  private add(event: string, listener: (...args: any[]) => void, once: boolean): Unsubscribe {
    const registration: Registration = { listener, once, active: true };
    const list = this.registrations.get(event) ?? [];
    this.registrations.set(event, list);
    list.push(registration);
    return () => {
      this.remove(event, registration);
    };
  }

  private remove(event: string, registration: Registration): boolean {
    if (!registration.active) {
      return false;
    }
    registration.active = false;
    const list = this.registrations.get(event) ?? [];
    list.splice(list.indexOf(registration), 1);
    return true;
  }

  /** Whether `registration` is still there to be called; a once registration goes away here. */
  private take(event: string, registration: Registration): boolean {
    if (!registration.active) {
      return false;
    }
    if (registration.once) {
      this.remove(event, registration);
    }
    return true;
  }
}
