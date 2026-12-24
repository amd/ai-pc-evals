// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { EventBus } from "../src/bus.ts";

type Events = {
  open: { path: string };
  save: { path: string; bytes: number };
  close: undefined;
};

test("emit calls listeners in registration order with the payload", () => {
  const bus = new EventBus<Events>();
  const seen: string[] = [];
  bus.on("open", (e) => seen.push(`first ${e.path}`));
  bus.on("open", (e) => seen.push(`second ${e.path}`));
  bus.on("save", (e) => seen.push(`save ${e.bytes}`));
  assert.equal(bus.emit("open", { path: "a.txt" }), 2);
  assert.deepEqual(seen, ["first a.txt", "second a.txt"]);
});

test("emit with no listeners calls nothing", () => {
  const bus = new EventBus<Events>();
  assert.equal(bus.emit("close", undefined), 0);
});

test("the function returned by on removes that registration only", () => {
  const bus = new EventBus<Events>();
  const seen: string[] = [];
  const stopFirst = bus.on("open", () => seen.push("first"));
  bus.on("open", () => seen.push("second"));
  stopFirst();
  stopFirst();
  bus.emit("open", { path: "a.txt" });
  assert.deepEqual(seen, ["second"]);
});

test("a listener registered twice is called twice", () => {
  const bus = new EventBus<Events>();
  let calls = 0;
  const listener = () => {
    calls++;
  };
  const stop = bus.on("close", listener);
  bus.on("close", listener);
  assert.equal(bus.emit("close", undefined), 2);
  stop();
  stop();
  assert.equal(bus.emit("close", undefined), 1);
  assert.equal(calls, 3);
});

test("listenerCount counts one event or all of them", () => {
  const bus = new EventBus<Events>();
  bus.on("open", () => {});
  bus.on("open", () => {});
  const stop = bus.on("save", () => {});
  assert.equal(bus.listenerCount("open"), 2);
  assert.equal(bus.listenerCount("close"), 0);
  assert.equal(bus.listenerCount(), 3);
  stop();
  assert.equal(bus.listenerCount(), 2);
});

test("an error thrown by a listener reaches the caller of emit", () => {
  const bus = new EventBus<Events>();
  bus.on("close", () => {
    throw new RangeError("listener failed");
  });
  assert.throws(() => bus.emit("close", undefined), RangeError);
});
