// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

/** The events of one bus: event name to payload type. The name "*" is reserved. */
export type EventMap = Record<string, unknown>;

/** Called with the payload of one event. */
export type Listener<T> = (payload: T) => void;

/** Called for every event, with the event's name and then its payload. */
export type WildcardListener<Events extends EventMap> = (event: keyof Events & string, payload: Events[keyof Events]) => void;

/** Removes the registration it was returned for. Calling it again does nothing. */
export type Unsubscribe = () => void;
