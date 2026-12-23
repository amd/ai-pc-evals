// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { JobTable, readJobs } from "../src/jobs.ts";

test("add, get and remove a job", () => {
  const table = new JobTable();
  table.add({ name: "nightly-build", cron: "0 2 * * *", command: "make all" });
  assert.deepEqual(table.get("nightly-build"), { name: "nightly-build", cron: "0 2 * * *", command: "make all" });
  assert.equal(table.remove("nightly-build"), true);
  assert.equal(table.remove("nightly-build"), false);
  assert.equal(table.get("nightly-build"), undefined);
});

test("list is sorted by name", () => {
  const table = new JobTable();
  table.add({ name: "weekly-report", cron: "0 6 * * MON", command: "report" });
  table.add({ name: "clean-cache", cron: "30 3 * * *", command: "clean" });
  assert.deepEqual(table.list().map((job) => job.name), ["clean-cache", "weekly-report"]);
});

test("bad names, duplicates and empty commands are refused", () => {
  const table = new JobTable();
  table.add({ name: "a1", cron: "* * * * *", command: "true" });
  assert.throws(() => table.add({ name: "a1", cron: "* * * * *", command: "true" }), /already/);
  assert.throws(() => table.add({ name: "Nightly", cron: "* * * * *", command: "true" }), /bad job name/);
  assert.throws(() => table.add({ name: "1st", cron: "* * * * *", command: "true" }), /bad job name/);
  assert.throws(() => table.add({ name: "b", cron: "* * * * *", command: "  " }), /no command/);
});

test("readJobs skips blank lines and comments", () => {
  const table = readJobs("# build farm\n\nnightly | 0 2 * * * | make all\r\nweekly | 0 6 * * MON | report\n");
  assert.deepEqual(table.list(), [
    { name: "nightly", cron: "0 2 * * *", command: "make all" },
    { name: "weekly", cron: "0 6 * * MON", command: "report" },
  ]);
  assert.throws(() => readJobs("nightly 0 2 * * * make"), /line 1/);
});
