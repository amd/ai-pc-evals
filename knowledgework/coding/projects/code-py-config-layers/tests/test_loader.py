# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
import json

import pytest

from layerconf import ConfigError, load

DEFAULTS = {
    "debug": False,
    "port": 8000,
    "ratio": 0.5,
    "name": "app",
    "tags": ["red"],
    "server": {"host": "localhost", "port": 8080},
}


def write(tmp_path, name, data):
    path = tmp_path / name
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_defaults_alone(tmp_path):
    cfg = load(write(tmp_path, "defaults.json", DEFAULTS), environ={})
    assert cfg.as_dict() == DEFAULTS


def test_user_file_merges_sections(tmp_path):
    defaults = write(tmp_path, "defaults.json", DEFAULTS)
    user = write(tmp_path, "user.json", {"server": {"port": 9000}, "tags": ["blue", "green"]})
    cfg = load(defaults, user_path=user, environ={})
    assert cfg.get("server") == {"host": "localhost", "port": 9000}
    assert cfg.get("tags") == ["blue", "green"]


def test_environment_wins_and_is_converted(tmp_path):
    defaults = write(tmp_path, "defaults.json", DEFAULTS)
    user = write(tmp_path, "user.json", {"port": 8500})
    environ = {"APP_DEBUG": "yes", "APP_PORT": "9100", "APP_RATIO": "0.75", "APP_TAGS": "a,b", "PATH": "/bin"}
    cfg = load(defaults, user_path=user, environ=environ)
    assert cfg.get("debug") is True
    assert cfg.get("port") == 9100
    assert cfg.get("ratio") == 0.75
    assert cfg.get("tags") == ["a", "b"]


def test_environment_reaches_into_sections(tmp_path):
    defaults = write(tmp_path, "defaults.json", DEFAULTS)
    cfg = load(defaults, environ={"APP_SERVER__HOST": "example.org"})
    assert cfg.get("server") == {"host": "example.org", "port": 8080}


def test_other_prefix(tmp_path):
    defaults = write(tmp_path, "defaults.json", DEFAULTS)
    cfg = load(defaults, environ={"APP_PORT": "1", "SHOP_PORT": "2"}, prefix="SHOP_")
    assert cfg.get("port") == 2


def test_text_that_is_not_a_number(tmp_path):
    defaults = write(tmp_path, "defaults.json", DEFAULTS)
    with pytest.raises(ConfigError):
        load(defaults, environ={"APP_PORT": "eighty"})


def test_missing_defaults_file(tmp_path):
    with pytest.raises(ConfigError):
        load(tmp_path / "nowhere.json", environ={})
