// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { EventBus } from "../src/bus.ts";
import { attachLogger } from "../src/logger.ts";

type Events = {
  open: { path: string };
  save: { path: string; bytes: number };
  close: undefined;
};

test("the logger writes a line per listed event until it is detached", () => {
  const bus = new EventBus<Events>();
  const lines: string[] = [];
  const detach = attachLogger(bus, (line) => lines.push(line), ["open", "save"]);
  bus.emit("open", { path: "a.txt" });
  bus.emit("close", undefined);
  bus.emit("save", { path: "a.txt", bytes: 12 });
  detach();
  bus.emit("open", { path: "b.txt" });
  assert.deepEqual(lines, ['open {"path":"a.txt"}', 'save {"path":"a.txt","bytes":12}']);
  assert.equal(bus.listenerCount(), 0);
});
