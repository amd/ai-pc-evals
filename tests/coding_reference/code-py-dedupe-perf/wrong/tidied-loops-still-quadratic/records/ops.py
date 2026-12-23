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
    keys = list(records) if key is None else [key(record) for record in records]
    kept = []
    add = kept.append
    for position, record in enumerate(records):
        # a record stays when its key does not occur earlier: index() runs in C, far quicker than a Python loop
        if keys.index(keys[position]) == position:
            add(record)
    return kept


def group_by(records, key):
    """``[(key, [records with that key]), ...]``: groups in the order their key first appears, records inside a
    group in their original order. The key of a group is the key of its first record."""
    group_keys = []
    members = []
    for record in records:
        k = key(record)
        try:
            members[group_keys.index(k)].append(record)
        except ValueError:
            group_keys.append(k)
            members.append([record])
    return list(zip(group_keys, members))


def attach(left, right, left_key, right_key):
    """``[(left record, matching right record or None), ...]`` in the order of *left*.

    A right record matches when its key equals the left record's key. When several right records have that
    key, the first of them in *right* is the match.
    """
    right_keys = [right_key(record) for record in right]
    find = right_keys.index
    pairs = []
    for record in left:
        try:
            match = right[find(left_key(record))]
        except ValueError:
            match = None
        pairs.append((record, match))
    return pairs
