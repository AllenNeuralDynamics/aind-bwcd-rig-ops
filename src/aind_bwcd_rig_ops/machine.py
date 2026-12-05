"""Per-machine rig configuration, kept outside the installed package.

Drive letters and metadata file locations differ between machines and change
without a release, so they live in one TOML file on each rig PC. The packaged
profile keeps only settings shared by every machine running that rig.
"""

from __future__ import annotations

import json
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CONFIG_ENV_VAR = "AIND_RIG_OPS_CONFIG"
"""Environment variable naming the machine config file, overriding the default location."""

CONFIG_FILENAME = "rig.toml"


@dataclass(frozen=True)
class RecordingRoot:
    """A named folder recordings are written under, e.g. one per recording drive."""

    name: str
    path: Path


@dataclass(frozen=True)
class MachineConfig:
    """Paths that belong to one rig PC."""

    path: Path
    """The file this configuration was read from."""

    recording_roots: tuple[RecordingRoot, ...]
    instrument_json: Path
    """This rig's current ``instrument.json``; the acquisition takes its ``instrument_id`` from here."""

    rig_config: Path | None = None
    insertions_dir: Path | None = None


def default_config_path() -> Path:
    """Return where the machine config lives when neither ``--config`` nor the environment names one."""
    if os.name == "nt":
        program_data = os.environ.get("PROGRAMDATA", "C:/ProgramData")
        return Path(program_data) / "AIND" / "rig-ops" / CONFIG_FILENAME
    return Path("/etc/aind/rig-ops") / CONFIG_FILENAME


def config_path(explicit: Path | None = None) -> Path:
    """Pick the machine config file: an explicit path, then the environment, then the default."""
    if explicit is not None:
        return explicit
    from_env = os.environ.get(CONFIG_ENV_VAR)
    return Path(from_env) if from_env else default_config_path()


def load_machine_config(path: Path) -> MachineConfig:
    """Read and validate a machine config file."""
    if not path.is_file():
        raise FileNotFoundError(
            f"no machine config at {path}; create it (see the README) or point {CONFIG_ENV_VAR} or --config at one"
        )
    try:
        data = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"machine config {path} is not valid TOML: {exc}") from exc

    return MachineConfig(
        path=path,
        recording_roots=_recording_roots(data, path),
        instrument_json=_required_path(data, "instrument_json", path),
        rig_config=_optional_path(data, "rig_config", path),
        insertions_dir=_optional_path(data, "insertions_dir", path),
    )


def read_instrument_id(instrument_json: Path) -> str:
    """Return ``instrument_id`` from an ``instrument.json``."""
    try:
        document = json.loads(instrument_json.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"could not read instrument file {instrument_json}: {exc}") from exc

    instrument_id = document.get("instrument_id") if isinstance(document, dict) else None
    if not isinstance(instrument_id, str) or not instrument_id:
        raise ValueError(f"instrument file {instrument_json} has no instrument_id")
    return instrument_id


def _recording_roots(data: dict[str, Any], path: Path) -> tuple[RecordingRoot, ...]:
    raw = data.get("recording_roots")
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"machine config {path} needs at least one [[recording_roots]] entry")

    roots: list[RecordingRoot] = []
    for entry in raw:
        name = entry.get("name") if isinstance(entry, dict) else None
        root = entry.get("path") if isinstance(entry, dict) else None
        if not isinstance(name, str) or not name or not isinstance(root, str) or not root:
            raise ValueError(f"machine config {path}: each [[recording_roots]] entry needs a name and a path")
        roots.append(RecordingRoot(name=name, path=Path(root)))

    names = [root.name for root in roots]
    if len(set(names)) != len(names):
        raise ValueError(f"machine config {path}: recording root names must be unique, got {names}")
    return tuple(roots)


def _required_path(data: dict[str, Any], key: str, path: Path) -> Path:
    value = _optional_path(data, key, path)
    if value is None:
        raise ValueError(f"machine config {path} is missing {key!r}")
    return value


def _optional_path(data: dict[str, Any], key: str, path: Path) -> Path | None:
    value = data.get(key)
    if value is None:
        return None
    if not isinstance(value, str) or not value:
        raise ValueError(f"machine config {path}: {key!r} must be a non-empty path")
    return Path(value)
