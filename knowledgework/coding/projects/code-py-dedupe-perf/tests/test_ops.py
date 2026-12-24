# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
from records import attach, dedupe, group_by

ROWS = [{"id": 7, "city": "Oslo"}, {"id": 3, "city": "Rome"}, {"id": 7, "city": "Bergen"}]
CUSTOMERS = [{"id": 3, "name": "Ada"}, {"id": 7, "name": "Bo"}, {"id": 7, "name": "Cy"}]


def by_id(record):
    return record["id"]


def test_dedupe_keeps_the_first_of_each_key():
    assert dedupe(ROWS, key=by_id) == [ROWS[0], ROWS[1]]


def test_dedupe_without_a_key():
    assert dedupe(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]
    assert dedupe([]) == []


def test_group_by_keeps_first_appearance_order():
    assert group_by(ROWS, key=by_id) == [(7, [ROWS[0], ROWS[2]]), (3, [ROWS[1]])]


def test_attach_takes_the_first_match():
    pairs = attach(ROWS, CUSTOMERS, left_key=by_id, right_key=by_id)
    assert pairs == [(ROWS[0], CUSTOMERS[1]), (ROWS[1], CUSTOMERS[0]), (ROWS[2], CUSTOMERS[1])]


def test_attach_without_a_match():
    assert attach([{"id": 1}], CUSTOMERS, left_key=by_id, right_key=by_id) == [({"id": 1}, None)]
    assert attach(ROWS[:1], [], left_key=by_id, right_key=by_id) == [(ROWS[0], None)]


def test_inputs_are_left_alone():
    rows = list(ROWS)
    dedupe(rows, key=by_id)
    group_by(rows, key=by_id)
    attach(rows, CUSTOMERS, left_key=by_id, right_key=by_id)
    assert rows == ROWS
