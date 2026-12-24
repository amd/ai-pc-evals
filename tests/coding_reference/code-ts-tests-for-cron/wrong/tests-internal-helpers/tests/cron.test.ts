// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

import test from "node:test";
import assert from "node:assert/strict";
import { CronError, parseCron } from "../src/cron/parse.ts";
import { daysInMonth, isLeapYear, weekday } from "../src/cron/calendar.ts";
import { dayMatches, nextRun } from "../src/cron/next.ts";
import { FIELDS, parseField } from "../src/cron/fields.ts";

const range = (from: number, to: number, step = 1): number[] => {
  const out: number[] = [];
  for (let v = from; v <= to; v += step) {
    out.push(v);
  }
  return out;
};

const at = (year: number, month: number, day: number, hour: number, minute: number) => ({
  year,
  month,
  day,
  hour,
  minute,
});

/** A small seeded generator, so a failure always comes back the same. */
function random(seed: number): (n: number) => number {
  let state = seed >>> 0;
  return (n) => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state % n;
  };
}

test("each item form selects the documented values", () => {
  assert.deepEqual(parseCron("* * * * *"), {
    minutes: range(0, 59),
    hours: range(0, 23),
    days: range(1, 31),
    months: range(1, 12),
    weekdays: range(0, 6),
    anyDay: true,
    anyWeekday: true,
  });
  const s = parseCron("3-20/5 */6 */10 2-4 1-5");
  assert.deepEqual(s.minutes, [3, 8, 13, 18]);
  assert.deepEqual(s.hours, [0, 6, 12, 18]);
  assert.deepEqual(s.days, [1, 11, 21, 31]);
  assert.deepEqual(s.months, [2, 3, 4]);
  assert.deepEqual(s.weekdays, [1, 2, 3, 4, 5]);
  assert.deepEqual(parseCron("*/15 0 1 1 0").minutes, [0, 15, 30, 45]);
  assert.deepEqual(parseCron("59 23 31 12 6"), {
    minutes: [59], hours: [23], days: [31], months: [12], weekdays: [6], anyDay: false, anyWeekday: false,
  });
  assert.deepEqual(parseCron("5-5 0-23/23 2-30/7 * *").minutes, [5]);
  assert.deepEqual(parseCron("5-5 0-23/23 2-30/7 * *").hours, [0, 23]);
  assert.deepEqual(parseCron("5-5 0-23/23 2-30/7 * *").days, [2, 9, 16, 23, 30]);
  assert.deepEqual(parseCron("0 0 */90 * *").days, [1]);
  assert.deepEqual(parseCron("0-59/59 0 1 1-12/5 *").months, [1, 6, 11]);
});

test("parseField reads one field", () => {
  assert.deepEqual(parseField("3-20/5", FIELDS[0]), [3, 8, 13, 18]);
  assert.deepEqual(parseField("5-7", FIELDS[4]), [0, 5, 6]);
  assert.deepEqual(parseField("jan,JUL", FIELDS[3]), [1, 7]);
  assert.throws(() => parseField("60", FIELDS[0]), CronError);
});

test("dayMatches applies the day rule", () => {
  assert.equal(dayMatches(parseCron("0 0 13 * FRI"), 2026, 11, 6), true);
  assert.equal(dayMatches(parseCron("0 0 13 * *"), 2026, 11, 6), false);
});

test("lists are sorted and hold each value once", () => {
  const s = parseCron("30,5,5,10 20-22,21,0 31,1-3,2 12,1 6,0,6");
  assert.deepEqual(s.minutes, [5, 10, 30]);
  assert.deepEqual(s.hours, [0, 20, 21, 22]);
  assert.deepEqual(s.days, [1, 2, 3, 31]);
  assert.deepEqual(s.months, [1, 12]);
  assert.deepEqual(s.weekdays, [0, 6]);
});

test("names stand for months and weekdays in any case, and 7 is Sunday", () => {
  const s = parseCron("0 0 * jan,Jul,DEC mon-FRI");
  assert.deepEqual(s.months, [1, 7, 12]);
  assert.deepEqual(s.weekdays, [1, 2, 3, 4, 5]);
  assert.deepEqual(parseCron("0 0 * feb-Apr Sun").months, [2, 3, 4]);
  assert.deepEqual(parseCron("0 0 * * sun").weekdays, [0]);
  assert.deepEqual(parseCron("0 0 * * sat,SUN").weekdays, [0, 6]);
  assert.deepEqual(parseCron("0 0 * * 7").weekdays, [0]);
  assert.deepEqual(parseCron("0 0 * * 0,7").weekdays, [0]);
  assert.deepEqual(parseCron("0 0 * * 5-7").weekdays, [0, 5, 6]);
  assert.deepEqual(parseCron("0 0 * * fri-7").weekdays, [0, 5, 6]);
  assert.deepEqual(parseCron("0 0 * * 0-7/2").weekdays, [0, 2, 4, 6]);
  const names = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"];
  names.forEach((name, i) => assert.deepEqual(parseCron(`0 0 1 ${name.toLowerCase()} *`).months, [i + 1]));
  ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"].forEach((name, i) =>
    assert.deepEqual(parseCron(`0 0 * * ${name}`).weekdays, [i]),
  );
});

test("fields are separated by any run of spaces and tabs", () => {
  const plain = parseCron("15 4 1 6 2");
  assert.deepEqual(parseCron("15  4\t1 \t 6   2"), plain);
  assert.deepEqual(parseCron("  15 4 1 6 2\t "), plain);
  assert.deepEqual(parseCron("\t15\t4\t1\t6\t2"), plain);
});

test("anyDay and anyWeekday say whether the day fields are exactly *", () => {
  const flags = (expr: string) => {
    const s = parseCron(expr);
    return [s.anyDay, s.anyWeekday];
  };
  assert.deepEqual(flags("0 0 * * *"), [true, true]);
  assert.deepEqual(flags("0 0 1 * *"), [false, true]);
  assert.deepEqual(flags("0 0 * * MON"), [true, false]);
  assert.deepEqual(flags("0 0 */1 * */1"), [false, false]);
  assert.deepEqual(flags("0 0 1-31 * 0-7"), [false, false]);
  assert.deepEqual(flags("0 0 */2 * *"), [false, true]);
  assert.deepEqual(parseCron("0 0 */1 * *").days, range(1, 31));
});

test("every kind of bad expression throws a CronError", () => {
  const bad = [
    "", "   ", "* * * *", "* * * * * *", "0 0 * * * 2026",
    "60 * * * *", "* 24 * * *", "* * 0 * *", "* * 32 * *", "* * * 0 *", "* * * 13 *", "* * * * 8",
    "0-60 * * * *", "* * * * 6-8",
    "20-3 * * * *", "* * * * FRI-MON", "* * * DEC-JAN *", "* 5-4 * * *",
    "*/0 * * * *", "0-59/0 * * * *", "*/x * * * *", "*/ * * * *", "*/-1 * * * *", "5/10 * * * *", "* * * JAN/2 *",
    "1,,2 * * * *", "1, * * * *", ",1 * * * *", "* * * * MON,",
    "* * * JANUARY *", "* * * FOO *", "* * * MON *", "* * * * JAN", "JAN * * * *", "* * MON * *",
    "-1 * * * *", "1.5 * * * *", "? * * * *", "* * ? * *", "1-2-3 * * * *", "1- * * * *", "* * L * *",
  ];
  for (const expr of bad) {
    assert.throws(() => parseCron(expr), CronError, JSON.stringify(expr));
  }
  let caught: unknown;
  try {
    parseCron("61 * * * *");
  } catch (err) {
    caught = err;
  }
  assert.ok(caught instanceof CronError);
  assert.ok(caught instanceof Error);
});

test("leap years follow the Gregorian rules", () => {
  for (const year of [2024, 2000, 1600, 2400, 1996, 4]) {
    assert.equal(isLeapYear(year), true, String(year));
  }
  for (const year of [2023, 2100, 1900, 2200, 2300, 1800, 2001]) {
    assert.equal(isLeapYear(year), false, String(year));
  }
  for (let year = 1583; year <= 2800; year++) {
    const expected = year % 400 === 0 || (year % 4 === 0 && year % 100 !== 0);
    assert.equal(isLeapYear(year), expected, String(year));
  }
});

test("daysInMonth knows every month's length", () => {
  const common = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  for (const year of [2023, 2024, 2000, 2100, 1900]) {
    for (let month = 1; month <= 12; month++) {
      const expected = month === 2 && isLeapYear(year) ? 29 : common[month - 1];
      assert.equal(daysInMonth(year, month), expected, `${year}-${month}`);
    }
  }
  assert.equal(daysInMonth(2000, 2), 29);
  assert.equal(daysInMonth(2100, 2), 28);
});

test("weekday agrees with the calendar on every day of many years", () => {
  assert.equal(weekday(2026, 12, 7), 1);
  assert.equal(weekday(1970, 1, 1), 4);
  assert.equal(weekday(2000, 2, 29), 2);
  assert.equal(weekday(2100, 3, 1), 1);
  const next = random(7);
  for (let i = 0; i < 3000; i++) {
    const year = 1600 + next(900);
    const month = 1 + next(12);
    const day = 1 + next(daysInMonth(year, month));
    // Date.UTC is only an independent oracle here, in UTC, so no time zone is involved.
    const expected = new Date(Date.UTC(year, month - 1, day)).getUTCDay();
    assert.equal(weekday(year, month, day), expected, `${year}-${month}-${day}`);
  }
});

test("nextRun returns the first matching minute strictly after the given one", () => {
  const hourly = parseCron("30 * * * *");
  assert.deepEqual(nextRun(hourly, at(2026, 5, 10, 10, 15)), at(2026, 5, 10, 10, 30));
  assert.deepEqual(nextRun(hourly, at(2026, 5, 10, 10, 30)), at(2026, 5, 10, 11, 30));
  assert.deepEqual(nextRun(hourly, at(2026, 5, 10, 10, 45)), at(2026, 5, 10, 11, 30));
  assert.deepEqual(nextRun(hourly, at(2026, 5, 31, 23, 45)), at(2026, 6, 1, 0, 30));
  assert.deepEqual(nextRun(hourly, at(2026, 12, 31, 23, 31)), at(2027, 1, 1, 0, 30));
  const everyMinute = parseCron("* * * * *");
  assert.deepEqual(nextRun(everyMinute, at(2026, 2, 28, 23, 59)), at(2026, 3, 1, 0, 0));
  assert.deepEqual(nextRun(everyMinute, at(2028, 2, 28, 23, 59)), at(2028, 2, 29, 0, 0));
  assert.deepEqual(nextRun(everyMinute, at(2026, 4, 30, 23, 59)), at(2026, 5, 1, 0, 0));
  assert.deepEqual(nextRun(everyMinute, at(2026, 7, 4, 8, 0)), at(2026, 7, 4, 8, 1));
  const twice = parseCron("10,40 9,17 * * *");
  assert.deepEqual(nextRun(twice, at(2026, 1, 5, 9, 20)), at(2026, 1, 5, 9, 40));
  assert.deepEqual(nextRun(twice, at(2026, 1, 5, 9, 45)), at(2026, 1, 5, 17, 10));
  assert.deepEqual(nextRun(twice, at(2026, 1, 5, 17, 40)), at(2026, 1, 6, 9, 10));
  assert.deepEqual(nextRun(parseCron("0 12 1 JUL *"), at(2026, 7, 1, 12, 0)), at(2027, 7, 1, 12, 0));
  assert.deepEqual(nextRun(parseCron("0 0 31 * *"), at(2026, 4, 1, 0, 0)), at(2026, 5, 31, 0, 0));
});

test("the day rule: either day field when both are restricted, only the other when one is *", () => {
  // 2026-11-01 is a Sunday; Friday the 13th falls in November 2026.
  const either = parseCron("0 0 13 * FRI");
  assert.deepEqual(nextRun(either, at(2026, 11, 1, 0, 0)), at(2026, 11, 6, 0, 0));
  assert.deepEqual(nextRun(either, at(2026, 11, 6, 0, 0)), at(2026, 11, 13, 0, 0));
  assert.deepEqual(nextRun(either, at(2026, 11, 13, 0, 0)), at(2026, 11, 20, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 10 * MON"), at(2026, 11, 1, 0, 0)), at(2026, 11, 2, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 3 * MON"), at(2026, 11, 1, 0, 0)), at(2026, 11, 2, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 3 * SAT"), at(2026, 11, 1, 0, 0)), at(2026, 11, 3, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 * * FRI"), at(2026, 11, 1, 0, 0)), at(2026, 11, 6, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 13 * *"), at(2026, 11, 1, 0, 0)), at(2026, 11, 13, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 * * 7"), at(2026, 11, 2, 0, 0)), at(2026, 11, 8, 0, 0));
  // */2 restricts the day of month, so the rule is "either" again: the 3rd, or a Monday.
  assert.deepEqual(nextRun(parseCron("0 0 */2 * MON"), at(2026, 11, 2, 12, 0)), at(2026, 11, 3, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 */2 * *"), at(2026, 11, 1, 12, 0)), at(2026, 11, 3, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 1-31 * SUN"), at(2026, 11, 1, 12, 0)), at(2026, 11, 2, 0, 0));
});

test("29 February is found across century years, and impossible dates give null", () => {
  const leapDay = parseCron("0 0 29 2 *");
  assert.deepEqual(nextRun(leapDay, at(2026, 3, 1, 0, 0)), at(2028, 2, 29, 0, 0));
  assert.deepEqual(nextRun(leapDay, at(1997, 1, 1, 0, 0)), at(2000, 2, 29, 0, 0));
  assert.deepEqual(nextRun(leapDay, at(2097, 3, 1, 0, 0)), at(2104, 2, 29, 0, 0));
  // The longest gap: eight years to the minute, and the window includes its last minute.
  assert.deepEqual(nextRun(leapDay, at(2096, 2, 29, 0, 0)), at(2104, 2, 29, 0, 0));
  assert.deepEqual(nextRun(parseCron("1 0 29 2 *"), at(2096, 2, 29, 0, 1)), at(2104, 2, 29, 0, 1));
  assert.equal(nextRun(parseCron("0 0 30 2 *"), at(2026, 1, 1, 0, 0)), null);
  assert.equal(nextRun(parseCron("0 0 31 4 *"), at(2026, 1, 1, 0, 0)), null);
  assert.equal(nextRun(parseCron("0 0 31 APR,JUN,SEP,NOV *"), at(2026, 1, 1, 0, 0)), null);
  assert.deepEqual(nextRun(parseCron("0 0 31 APR,JUN,SEP,NOV FRI"), at(2026, 11, 1, 0, 0)), at(2026, 11, 6, 0, 0));
  assert.deepEqual(nextRun(parseCron("0 0 29 2 *"), at(2032, 3, 1, 0, 0)), at(2036, 2, 29, 0, 0));
});

test("nextRun matches a brute-force search on random schedules", () => {
  const next = random(2026);
  const bounds: Array<[number, number]> = [[0, 59], [0, 23], [1, 31], [1, 12], [0, 6]];
  const pick = (lo: number, hi: number): number[] => {
    const count = 1 + next(4);
    return [...new Set(Array.from({ length: count }, () => lo + next(hi - lo + 1)))].sort((a, b) => a - b);
  };
  const dayMs = 86400000;
  for (let i = 0; i < 250; i++) {
    const star = bounds.map(() => next(3) === 0);
    const sets = bounds.map(([lo, hi], f) => (star[f] ? range(lo, hi) : pick(lo, hi)));
    const expr = sets.map((values, f) => (star[f] ? "*" : values.join(","))).join(" ");
    const after = at(1990 + next(200), 1 + next(12), 1 + next(28), next(24), next(60));
    const limit = Date.UTC(after.year + 8, after.month - 1, after.day, after.hour, after.minute);
    const start = Date.UTC(after.year, after.month - 1, after.day);
    let expected: ReturnType<typeof at> | null = null;
    for (let t = start; t <= limit && expected === null; t += dayMs) {
      const date = new Date(t);
      const dom = sets[2].includes(date.getUTCDate());
      const dow = sets[4].includes(date.getUTCDay());
      const dayOk = star[2] && star[4] ? true : star[2] ? dow : star[4] ? dom : dom || dow;
      if (!dayOk || !sets[3].includes(date.getUTCMonth() + 1)) {
        continue;
      }
      for (const hour of sets[1]) {
        for (const minute of sets[0]) {
          const when = t + (hour * 60 + minute) * 60000;
          const startMinute = Date.UTC(after.year, after.month - 1, after.day, after.hour, after.minute);
          if (expected === null && when > startMinute && when <= limit) {
            expected = at(date.getUTCFullYear(), date.getUTCMonth() + 1, date.getUTCDate(), hour, minute);
          }
        }
      }
    }
    assert.deepEqual(nextRun(parseCron(expr), after), expected, `${expr} after ${JSON.stringify(after)}`);
  }
});
