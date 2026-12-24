# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Put one layer of settings over another."""
import copy

from layerconf.coerce import coerce


def overlay(base, top):
    """*base* with *top* laid over it: sections merge key by key, anything else is replaced. Neither is changed."""
    out = copy.deepcopy(base)
    for key, value in top.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = overlay(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def apply_env(config, tree, defaults):
    """*config* with the environment's settings (*tree*, nested dicts of text) laid over it.

    Each piece of text is converted to the type its setting has in *defaults*.
    """
    out = copy.deepcopy(config)
    _apply(out, tree, defaults, [])
    return out


def _apply(node, tree, defaults, trail):
    for key, value in tree.items():
        path = trail + [key]
        if isinstance(value, dict):
            child = node.get(key)
            if not isinstance(child, dict):
                child = node[key] = {}
            inner = defaults.get(key)
            _apply(child, value, inner if isinstance(inner, dict) else {}, path)
        else:
            node[key] = coerce(value, defaults.get(key), ".".join(path))
