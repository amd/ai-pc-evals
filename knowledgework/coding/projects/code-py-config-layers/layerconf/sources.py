# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Where settings come from: JSON files and the environment."""
import json

from layerconf.errors import ConfigError

SEPARATOR = "__"


def read_json(path):
    """The settings in the JSON file at *path*: one object, possibly with objects inside."""
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except OSError as exc:
        raise ConfigError(f"cannot read {path}: {exc}") from exc
    except ValueError as exc:
        raise ConfigError(f"{path} is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError(f"{path} must hold a JSON object")
    return data


def env_tree(environ, prefix):
    """The variables of *environ* that start with *prefix*, as nested dicts of text.

    The rest of the name is lower-cased and split on a double underscore, one level per part:
    ``APP_SERVER__MAX_CONNECTIONS=10`` becomes ``{"server": {"max_connections": "10"}}``.
    """
    tree = {}
    for name in sorted(environ):
        if not name.upper().startswith(prefix.upper()):
            continue
        parts = name[len(prefix):].lower().split(SEPARATOR)
        if not all(parts):
            raise ConfigError(f"{name}: an empty name between underscores")
        node = tree
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            if not isinstance(node, dict):
                raise ConfigError(f"{name}: {part} is both a setting and a section")
        if isinstance(node.get(parts[-1]), dict):
            raise ConfigError(f"{name}: {parts[-1]} is both a setting and a section")
        node[parts[-1]] = environ[name]
    return tree
