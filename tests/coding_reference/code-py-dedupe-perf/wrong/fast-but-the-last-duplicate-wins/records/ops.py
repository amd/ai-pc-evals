# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Deduplicate, group and join lists of records.

A record can be anything; a *key function* takes a record and returns its key. Keys are hashable, and two keys
are the same when they are equal. Every function here calls the key function once per record, keeps the order
its docstring promises, and never changes the lists it is given.
"""


def dedupe(records, key=None):
    """The records with a key not seen before, in their original order: of several records with the same key
    the first one stays. Without *key* a record is its own key."""
    by_key = {}
    for record in records:
        by_key[record if key is None else key(record)] = record
    return list(by_key.values())


def group_by(records, key):
    """``[(key, [records with that key]), ...]``: groups in the order their key first appears, records inside a
    group in their original order. The key of a group is the key of its first record."""
    groups = {}
    for record in records:
        groups.setdefault(key(record), []).append(record)
    return list(groups.items())


def attach(left, right, left_key, right_key):
    """``[(left record, matching right record or None), ...]`` in the order of *left*.

    A right record matches when its key equals the left record's key. When several right records have that
    key, the first of them in *right* is the match.
    """
    by_key = {right_key(record): record for record in right}
    return [(record, by_key.get(left_key(record))) for record in left]
