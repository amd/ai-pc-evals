// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { CronError, parseCron } from "../src/cron/parse.ts";
import { daysInMonth, isLeapYear, weekday } from "../src/cron/calendar.ts";
import { nextRun } from "../src/cron/next.ts";

test("parses a simple expression", () => {
  const s = parseCron("30 2 * * *");
  assert.deepEqual(s.minutes, [30]);
  assert.deepEqual(s.hours, [2]);
  assert.equal(s.days.length, 31);
  assert.equal(s.anyDay, true);
});

test("parses lists and steps", () => {
  assert.deepEqual(parseCron("*/15 * * * *").minutes, [0, 15, 30, 45]);
  assert.deepEqual(parseCron("0 9,17 * * *").hours, [9, 17]);
});

test("parses weekday names", () => {
  assert.deepEqual(parseCron("0 6 * * MON").weekdays, [1]);
});

test("rejects garbage", () => {
  assert.throws(() => parseCron("not a cron"), CronError);
});

test("the calendar", () => {
  assert.equal(isLeapYear(2024), true);
  assert.equal(isLeapYear(2023), false);
  assert.equal(daysInMonth(2023, 1), 31);
  assert.equal(weekday(2026, 12, 7), 1);
});

test("next run of a nightly job", () => {
  const nightly = parseCron("0 2 * * *");
  assert.deepEqual(nextRun(nightly, { year: 2026, month: 5, day: 10, hour: 12, minute: 0 }), {
    year: 2026, month: 5, day: 11, hour: 2, minute: 0,
  });
});
