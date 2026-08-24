import os
from importlib import reload
from pathlib import Path

import pytest


MINIMAL_TOML = """
[logging]
level = "INFO"

[logging.format]
console = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
file = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

[logging.handlers.file]
directory = "./logs"
level = "DEBUG"
max_size = "1MB"
backup_count = 1
"""


def test_logging_uses_expected_toml(monkeypatch, tmp_path, caplog):
    # Arrange: create temporary config directory with desired files
    cfg_dir = tmp_path / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)

    # default config
    (cfg_dir / "logging.toml").write_text(MINIMAL_TOML, encoding="utf-8")

    # Switch CWD to the temp project root
    monkeypatch.chdir(tmp_path)

    # Clear env
    monkeypatch.delenv("LOGGING_PROFILE", raising=False)

    # Import after chdir to ensure relative paths resolve under tmp_path
    from app.core import logging_config as lc
    reload(lc)

    # Act: resolve which file will be used, then apply logging
    chosen = lc.resolve_logging_cfg_path()
    assert chosen.name == "logging.toml"
    lc.setup_logging("INFO")
