# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import pytest

from layerconf import Config, ConfigError, ConfigTypeError

SETTINGS = {
    "debug": True,
    "port": 8000,
    "ratio": 0.5,
    "name": "app",
    "server": {"hosts": ["a", "b"], "tls": {"enabled": False}},
}


def test_typed_getters():
    cfg = Config(SETTINGS)
    assert cfg.get_bool("debug") is True
    assert cfg.get_int("port") == 8000
    assert cfg.get_float("ratio") == 0.5
    assert cfg.get_str("name") == "app"
    assert cfg.get_list("server.hosts") == ["a", "b"]
    assert cfg.get_bool("server.tls.enabled") is False


def test_getters_do_not_convert():
    cfg = Config({"port": "8000", "debug": 1, "count": True})
    with pytest.raises(ConfigTypeError):
        cfg.get_int("port")
    with pytest.raises(ConfigTypeError):
        cfg.get_bool("debug")
    with pytest.raises(ConfigTypeError):
        cfg.get_int("count")


def test_missing_setting():
    cfg = Config(SETTINGS)
    assert cfg.get("server.nope") is None
    assert cfg.get("server.nope", 3) == 3
    with pytest.raises(ConfigError):
        cfg.get_int("server.nope")


def test_copies_are_handed_out():
    cfg = Config(SETTINGS)
    cfg.get_list("server.hosts").append("c")
    cfg.as_dict()["port"] = 1
    assert cfg.get_list("server.hosts") == ["a", "b"]
    assert cfg.get_int("port") == 8000
