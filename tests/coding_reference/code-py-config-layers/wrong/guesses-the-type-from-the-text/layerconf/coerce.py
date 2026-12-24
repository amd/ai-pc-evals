# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Turn the text of an environment variable into the type a setting has in the defaults."""
from layerconf.errors import ConfigError

_TRUE = {"true", "yes", "on", "1"}
_FALSE = {"false", "no", "off", "0"}


def coerce(text, like, name):
    """*text* as a value of the same type as *like*, the setting's default. *name* is for error messages.

    Without a default to go by (``like`` is None) the text is kept as it is.
    """
    if isinstance(like, str):
        return text
    if like is None:
        return _guess(text)
    if isinstance(like, bool):  # before int: a bool is an int in Python
        word = text.strip().lower()
        if word in _TRUE:
            return True
        if word in _FALSE:
            return False
        raise ConfigError(f"{name}: {text!r} is not a yes/no value")
    if isinstance(like, int):
        return _number(int, text, name)
    if isinstance(like, float):
        return _number(float, text, name)
    if isinstance(like, list):
        if not text.strip():
            return []
        return [_guess(item) for item in text.split(",")]
    raise ConfigError(f"{name}: a whole section cannot be set from one variable")


def _number(kind, text, name):
    try:
        return kind(text.strip())
    except ValueError:
        raise ConfigError(f"{name}: {text!r} is not a number") from None


def _guess(text):
    """With no default to go by, read the text the way it looks."""
    word = text.strip().lower()
    if word in ("true", "false"):
        return word == "true"
    for kind in (int, float):
        try:
            return kind(word)
        except ValueError:
            pass
    if "," in text:
        return [_guess(item) for item in text.split(",")]
    return text.strip()
