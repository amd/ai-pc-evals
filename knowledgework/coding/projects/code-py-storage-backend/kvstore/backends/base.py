# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""What every storage backend offers. Keys and values are text."""
from abc import ABC, abstractmethod


class Backend(ABC):
    """A place where keys and their values are kept. Code outside a backend uses only these five methods."""

    @abstractmethod
    def get(self, key):
        """The value stored under *key*. Raises KeyError when there is none."""

    @abstractmethod
    def set(self, key, value):
        """Store *value* under *key*, replacing what was there."""

    @abstractmethod
    def delete(self, key):
        """Remove *key*. Raises KeyError when there is none."""

    @abstractmethod
    def keys(self):
        """Every key, as a list in ascending order."""

    def close(self):
        """Release what the backend holds open. The backend is not used afterwards."""
