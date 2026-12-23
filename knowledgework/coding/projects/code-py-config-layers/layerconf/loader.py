# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Build a Config from its layers."""
import os

from layerconf.access import Config
from layerconf.merge import apply_env, overlay
from layerconf.sources import env_tree, read_json


def load(defaults_path, user_path=None, environ=None, prefix="APP_"):
    """The configuration: the defaults file, the user's file over it (when given), the environment over both.

    *environ* is a mapping of variable names to text; the process environment when left out.
    """
    defaults = read_json(defaults_path)
    settings = defaults
    if user_path is not None:
        settings = overlay(settings, read_json(user_path))
    variables = os.environ if environ is None else environ
    settings = apply_env(settings, env_tree(variables, prefix), defaults)
    return Config(settings)
