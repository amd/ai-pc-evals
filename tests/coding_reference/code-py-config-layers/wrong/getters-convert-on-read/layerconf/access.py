# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Read settings by dotted path, with the type checked."""
import copy

from layerconf.errors import ConfigError, ConfigTypeError

_MISSING = object()
_YES = {"true", "yes", "on", "1"}
_NO = {"false", "no", "off", "0"}


class Config:
    """Settings as loaded. A path is the names of the sections and the setting, joined by dots."""

    def __init__(self, settings):
        self._settings = copy.deepcopy(settings)

    def _find(self, path):
        node = self._settings
        for part in path.split("."):
            if not isinstance(node, dict) or part not in node:
                return _MISSING
            node = node[part]
        return node

    def get(self, path, default=None):
        """The value at *path* as it is, or *default* when there is none."""
        value = self._find(path)
        return default if value is _MISSING else copy.deepcopy(value)

    def _typed(self, path, kind, word):
        value = self._find(path)
        if value is _MISSING:
            raise ConfigError(f"no setting {path}")
        wrong_bool = isinstance(value, bool) and kind is not bool
        if not isinstance(value, kind) or wrong_bool:
            raise ConfigTypeError(f"{path} is {type(value).__name__} {value!r}, not {word}")
        return copy.deepcopy(value)

    def get_str(self, path):
        return self._typed(path, str, "text")

    def get_int(self, path):
        value = self._find(path)
        if isinstance(value, str) and value.strip().lstrip("-").isdigit():
            return int(value)
        return self._typed(path, int, "a whole number")

    def get_float(self, path):
        return self._typed(path, float, "a decimal number")

    def get_bool(self, path):
        value = self._find(path)
        if isinstance(value, str) and value.strip().lower() in _YES | _NO:
            return value.strip().lower() in _YES
        return self._typed(path, bool, "a yes/no value")

    def get_list(self, path):
        value = self._find(path)
        if isinstance(value, str):
            value = [item.strip() for item in value.split(",")] if value.strip() else []
        if isinstance(value, list):
            return [_number(item) for item in value]
        return self._typed(path, list, "a list")

    def as_dict(self):
        """A copy of every setting."""
        return copy.deepcopy(self._settings)


def _number(item):
    if isinstance(item, str):
        for kind in (int, float):
            try:
                return kind(item)
            except ValueError:
                pass
    return item
