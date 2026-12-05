"""Tests for the per-machine config file."""

import json
from pathlib import Path

import pytest

from aind_bwcd_rig_ops import machine
from aind_bwcd_rig_ops.machine import config_path, load_machine_config, read_instrument_id
from tests.conftest import write_machine_config


def test_load_reads_roots_in_order_and_optional_paths(tmp_path):
    config = write_machine_config(
        tmp_path / "rig.toml",
        roots=[Path("D:/ecephys"), Path("E:/ecephys")],
        instrument_json=Path("C:/metadata/instrument.json"),
        rig_config=Path("C:/metadata/rig_config.json"),
    )

    loaded = load_machine_config(config)

    assert loaded.path == config
    assert [(root.name, root.path) for root in loaded.recording_roots] == [
        ("root1", Path("D:/ecephys")),
        ("root2", Path("E:/ecephys")),
    ]
    assert loaded.instrument_json == Path("C:/metadata/instrument.json")
    assert loaded.rig_config == Path("C:/metadata/rig_config.json")
    assert loaded.insertions_dir is None


def test_missing_file_says_how_to_point_at_one(tmp_path):
    with pytest.raises(FileNotFoundError, match=machine.CONFIG_ENV_VAR):
        load_machine_config(tmp_path / "absent.toml")


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ('[[recording_roots]]\nname = "d"\npath = "D:/x"\n', "missing 'instrument_json'"),
        ('instrument_json = "i.json"\n', r"at least one \[\[recording_roots\]\]"),
        ('instrument_json = "i.json"\n[[recording_roots]]\nname = "d"\n', "needs a name and a path"),
        (
            (
                'instrument_json = "i.json"\n[[recording_roots]]\nname = "d"\npath = "D:/a"\n'
                '[[recording_roots]]\nname = "d"\npath = "E:/a"\n'
            ),
            "must be unique",
        ),
        ("instrument_json = \n", "not valid TOML"),
    ],
)
def test_invalid_configs_are_rejected_with_the_reason(tmp_path, body, message):
    config = tmp_path / "rig.toml"
    config.write_text(body)

    with pytest.raises(ValueError, match=message):
        load_machine_config(config)


def test_read_instrument_id(tmp_path):
    instrument = tmp_path / "instrument.json"
    instrument.write_text(json.dumps({"instrument_id": "323_EPHYS2-VR_20261204", "modalities": []}))

    assert read_instrument_id(instrument) == "323_EPHYS2-VR_20261204"


@pytest.mark.parametrize("content", ["{}", '{"instrument_id": ""}', "[]", "not json"])
def test_read_instrument_id_rejects_files_without_one(tmp_path, content):
    instrument = tmp_path / "instrument.json"
    instrument.write_text(content)

    with pytest.raises(ValueError, match=str(instrument)):
        read_instrument_id(instrument)


def test_read_instrument_id_reports_a_missing_file(tmp_path):
    with pytest.raises(ValueError, match="could not read instrument file"):
        read_instrument_id(tmp_path / "absent.json")


def test_config_path_prefers_explicit_then_environment_then_default(monkeypatch, tmp_path):
    monkeypatch.delenv(machine.CONFIG_ENV_VAR, raising=False)
    assert config_path() == machine.default_config_path()

    monkeypatch.setenv(machine.CONFIG_ENV_VAR, str(tmp_path / "from-env.toml"))
    assert config_path() == tmp_path / "from-env.toml"

    assert config_path(tmp_path / "explicit.toml") == tmp_path / "explicit.toml"


def test_default_config_path_is_named_rig_toml():
    assert machine.default_config_path().name == "rig.toml"
