# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from layerconf.errors import ConfigError
from layerconf.sources import env_tree, read_json


def test_env_tree_nests_on_double_underscores():
    environ = {
        "APP_DEBUG": "1",
        "APP_SERVER__PORT": "8080",
        "APP_SERVER__MAX_CONNECTIONS": "10",
        "app_server__tls__enabled": "no",
        "HOME": "/home/me",
    }
    assert env_tree(environ, "APP_") == {
        "debug": "1",
        "server": {"port": "8080", "max_connections": "10", "tls": {"enabled": "no"}},
    }


def test_env_tree_rejects_empty_names():
    with pytest.raises(ConfigError):
        env_tree({"APP_SERVER____PORT": "1"}, "APP_")


def test_read_json_wants_an_object(tmp_path):
    path = tmp_path / "list.json"
    path.write_text("[1, 2]", encoding="utf-8")
    with pytest.raises(ConfigError):
        read_json(path)
