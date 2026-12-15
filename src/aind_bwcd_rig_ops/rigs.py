"""Explicit rig registry for BWCD operator commands."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from aind_bwcd_rig_ops.computers import RegistryUnavailable, identify

Modality = Literal["ecephys", "behavior"]

_PACKAGE_DIR = Path(__file__).resolve().parent
_PROFILE_DIR = _PACKAGE_DIR / "profiles"
_MACHINE_CONFIG_DIR = _PACKAGE_DIR / "machine_configs"


@dataclass(frozen=True)
class RigDefinition:
    """What is fixed about a rig across the machines that run it."""

    name: str
    modality: Modality
    builder_profile: Path
    """Packaged settings shared by every machine running this rig; machine paths come from the machine config."""

    recording_globs: tuple[str, ...] = ("*",)
    expected_modalities: tuple[str, ...] = ("ecephys", "behavior")
    """Modality folders a complete session holds once every rig has pushed."""
    computer_id: str | None = None
    """Logical registry id of the machine this rig runs on, e.g. ``ND_Ephys.2-Ephys``."""
    machine_config_template: Path | None = None
    """Example machine config that ``rig-ops init`` installs; its paths still need checking on the machine."""


_RIGS: tuple[RigDefinition, ...] = (
    RigDefinition(
        name="rig323-ephys",
        modality="ecephys",
        builder_profile=_PROFILE_DIR / "rig323_ephys.toml",
        machine_config_template=_MACHINE_CONFIG_DIR / "rig323_ephys.toml",
        computer_id="ND_Ephys.2-Ephys",
    ),
    RigDefinition(
        name="rig323-behavior",
        modality="behavior",
        builder_profile=_PROFILE_DIR / "rig323_behavior.toml",
        machine_config_template=_MACHINE_CONFIG_DIR / "rig323_behavior.toml",
        computer_id="ND_Ephys.2-Beh",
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


def detect_rig(*, registry: dict[str, Any] | None = None) -> RigDefinition:
    """Return the rig whose registered computer is the machine running this.

    Detection is what stops the ephys box being driven with the behavior
    profile. It is never a guess: anything unresolved raises so the operator
    names the rig instead.
    """
    identity = identify(registry=registry)
    for rig in _RIGS:
        if rig.computer_id == identity.computer_id:
            return rig

    known = ", ".join(rig.computer_id or rig.name for rig in _RIGS)
    raise ValueError(
        f"this machine is {identity.computer_id!r} ({identity.hostname}), which is not a configured rig; "
        f"configured: {known}"
    )


def resolve_rig(name: str | None = None, *, registry: dict[str, Any] | None = None) -> RigDefinition:
    """Return the named rig, or detect it from this machine when *name* is omitted."""
    if name is not None:
        return get_rig(name)

    try:
        return detect_rig(registry=registry)
    except (RegistryUnavailable, LookupError, ValueError) as exc:
        known = ", ".join(rig.name for rig in _RIGS)
        raise ValueError(f"could not detect this rig ({exc}); pass --rig explicitly, one of: {known}") from exc
