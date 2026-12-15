"""Per-machine rig configuration, kept outside the installed package.

Recording drives differ between machines and change without a release, so
they live in one TOML file on each rig PC. The packaged profile keeps only
settings shared by every machine running that rig.
"""

from __future__ import annotations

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
    """Settings that belong to one rig PC."""

    path: Path
    """The file this configuration was read from."""

    recording_roots: tuple[RecordingRoot, ...]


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


def install_template(template: Path, path: Path) -> Path:
    """Copy *template* to *path*, refusing to replace a config that already exists."""
    if path.exists():
        raise FileExistsError(f"a machine config already exists at {path}; edit it, or delete it to start over")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(template.read_text())
    return path


def load_machine_config(path: Path) -> MachineConfig:
    """Read and validate a machine config file."""
    if not path.is_file():
        raise FileNotFoundError(
            f"no machine config at {path}; run 'rig-ops init' to write one, or set {CONFIG_ENV_VAR} or --config"
        )
    try:
        data = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"machine config {path} is not valid TOML: {exc}") from exc

    return MachineConfig(path=path, recording_roots=_recording_roots(data, path))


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
