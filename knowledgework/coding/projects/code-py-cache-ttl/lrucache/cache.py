# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""A least-recently-used cache with a fixed capacity and a clock that can be replaced in tests."""
import time
from collections import OrderedDict

_MISSING = object()


class LRUCache:
    """Keeps at most *capacity* entries; writing one more drops the entry used longest ago.

    *clock* is a function without arguments that returns the current time in seconds. It is only ever read
    through ``self._clock()``, so a test can pass its own.
    """

    def __init__(self, capacity, clock=time.monotonic):
        if capacity < 1:
            raise ValueError("capacity must be at least 1")
        self.capacity = capacity
        self._clock = clock
        self._entries = OrderedDict()  # key -> (value, time written), least recently used first
        self._hits = 0
        self._misses = 0
        self._evictions = 0

    def put(self, key, value):
        """Store *value* under *key* and make it the most recently used entry."""
        if key in self._entries:
            del self._entries[key]
        elif len(self._entries) >= self.capacity:
            self._entries.popitem(last=False)
            self._evictions += 1
        self._entries[key] = (value, self._clock())

    def get(self, key, default=None):
        """The value under *key*, which becomes the most recently used entry; *default* without one."""
        entry = self._entries.get(key, _MISSING)
        if entry is _MISSING:
            self._misses += 1
            return default
        self._entries.move_to_end(key)
        self._hits += 1
        return entry[0]

    def age(self, key):
        """Seconds since *key* was last written. Raises KeyError for a key the cache does not hold."""
        return self._clock() - self._entries[key][1]

    def keys(self):
        """The keys held, least recently used first."""
        return list(self._entries)

    def stats(self):
        """Counters since the cache was made."""
        return {"hits": self._hits, "misses": self._misses, "evictions": self._evictions}

    def __contains__(self, key):
        return key in self._entries

    def __len__(self):
        return len(self._entries)
