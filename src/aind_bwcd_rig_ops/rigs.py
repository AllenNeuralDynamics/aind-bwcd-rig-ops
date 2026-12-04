"""Explicit rig registry for BWCD operator commands."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Modality = Literal["ecephys", "behavior"]

_PACKAGE_DIR = Path(__file__).resolve().parent
_PROFILE_DIR = _PACKAGE_DIR / "profiles"


@dataclass(frozen=True)
class RigDefinition:
    """Local rig facts needed to translate operator commands into builder calls."""

    name: str
    modality: Modality
    builder_profile: Path
    recording_roots: tuple[Path, ...]
    expected_paths: tuple[Path, ...] = ()
    recording_globs: tuple[str, ...] = ("*",)
    expected_partial_modalities: tuple[Modality, ...] = ("ecephys", "behavior")


_RIGS: tuple[RigDefinition, ...] = (
    RigDefinition(
        name="rig323-ephys",
        modality="ecephys",
        builder_profile=_PROFILE_DIR / "rig323_ephys.toml",
        recording_roots=(Path("D:/ecephys"), Path("E:/ecephys")),
        expected_paths=(Path("C:/metadata/rig_config.json"), Path("C:/metadata/insertions")),
    ),
    RigDefinition(
        name="rig323-behavior",
        modality="behavior",
        builder_profile=_PROFILE_DIR / "rig323_behavior.toml",
        recording_roots=(Path("D:/behavior"),),
    ),
)


def list_rigs() -> tuple[RigDefinition, ...]:
    """Return all known rigs."""
    return _RIGS


def get_rig(name: str) -> RigDefinition:
    """Return a rig by operator-facing name."""
    for rig in _RIGS:
        if rig.name == name:
            return rig

    known = ", ".join(rig.name for rig in _RIGS)
    raise ValueError(f"unknown rig {name!r}; known rigs: {known}")
