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
    seen = set()
    kept = []
    for record in records:
        k = record if key is None else key(record)
        if k not in seen:
            seen.add(k)
            kept.append(record)
    return kept


def group_by(records, key):
    """``[(key, [records with that key]), ...]``: groups in the order their key first appears, records inside a
    group in their original order. The key of a group is the key of its first record."""
    members_of = {}
    groups = []
    for record in records:
        members = members_of.get(key(record))
        if members is None:
            members = members_of[key(record)] = [record]
            groups.append((key(record), members))
        else:
            members.append(record)
    return groups


def attach(left, right, left_key, right_key):
    """``[(left record, matching right record or None), ...]`` in the order of *left*.

    A right record matches when its key equals the left record's key. When several right records have that
    key, the first of them in *right* is the match.
    """
    first_with = {}
    for record in right:
        k = right_key(record)
        if k not in first_with:
            first_with[k] = (record,)
    pairs = []
    for record in left:
        found = first_with.get(left_key(record))
        pairs.append((record, found[0] if found else None))
    return pairs
