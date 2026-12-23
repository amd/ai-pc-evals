# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Backends by name."""
from kvstore.errors import UnknownBackendError

_FACTORIES = {}


def register(name, factory):
    """Make *factory* (a class or function that returns a Backend) available as *name*."""
    if name in _FACTORIES:
        raise ValueError(f"a backend named {name!r} is already registered")
    _FACTORIES[name] = factory


def available():
    """The names of the registered backends, in ascending order."""
    return sorted(_FACTORIES)


def create(name, **options):
    """A new backend of the kind registered as *name*; *options* go to its factory as keyword arguments."""
    try:
        factory = _FACTORIES[name]
    except KeyError:
        raise UnknownBackendError(f"no backend named {name!r}; there are: {', '.join(available())}") from None
    return factory(**options)
