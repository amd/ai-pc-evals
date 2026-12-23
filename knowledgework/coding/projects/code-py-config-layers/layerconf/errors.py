# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""What can go wrong with a configuration."""


class ConfigError(Exception):
    """A configuration that cannot be loaded or a setting that is not there."""


class ConfigTypeError(ConfigError):
    """A setting that is there but is not of the type the caller asked for."""
