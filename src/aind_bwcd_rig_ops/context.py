"""A rig as run on this machine: its packaged settings joined with the machine config."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aind_acquisition_builder.profiles import RigProfile, parse_profile

from aind_bwcd_rig_ops.machine import MachineConfig, config_path, load_machine_config, read_instrument_id
from aind_bwcd_rig_ops.rigs import RigDefinition, resolve_rig

MACHINE_FIELDS = frozenset(
    {"instrument_id", "source_root", "source_roots", "rig_config", "insertions", "insertions_dir"}
)
"""Builder profile fields that only the machine config may supply."""


@dataclass(frozen=True)
class RigContext:
    """Everything a command needs to act on one rig from this machine."""

    rig: RigDefinition
    machine: MachineConfig

    @property
    def recording_roots(self) -> tuple[Path, ...]:
        """Folders searched for recordings, in machine-config order."""
        return tuple(root.path for root in self.machine.recording_roots)

    def builder_profile(self) -> RigProfile:
        """Assemble the acquisition-builder profile from the packaged settings and this machine's paths."""
        fields = self.shared_settings()
        fields["instrument_id"] = read_instrument_id(self.machine.instrument_json)

        if self.rig.modality == "behavior":
            if len(self.machine.recording_roots) != 1:
                raise ValueError(
                    f"behavior rig {self.rig.name!r} records under exactly one root, but {self.machine.path} lists "
                    f"{len(self.machine.recording_roots)}"
                )
            fields["source_root"] = str(self.machine.recording_roots[0].path)
        else:
            if self.machine.rig_config is None:
                raise ValueError(f"ecephys rig {self.rig.name!r} needs rig_config in {self.machine.path}")
            fields["rig_config"] = str(self.machine.rig_config)
            fields["source_roots"] = [
                {"name": root.name, "path": str(root.path)} for root in self.machine.recording_roots
            ]
            if self.machine.insertions_dir is not None:
                fields["insertions_dir"] = str(self.machine.insertions_dir)

        return parse_profile(fields)

    def shared_settings(self) -> dict[str, Any]:
        """Read the packaged profile, refusing machine paths there so each has exactly one home."""
        fields = tomllib.loads(self.rig.builder_profile.read_text())
        if fields.get("modality") != self.rig.modality:
            raise ValueError(
                f"packaged profile {self.rig.builder_profile} is {fields.get('modality')!r}, but rig "
                f"{self.rig.name!r} is {self.rig.modality!r}"
            )
        misplaced = sorted(MACHINE_FIELDS & fields.keys())
        if misplaced:
            raise ValueError(
                f"packaged profile {self.rig.builder_profile} sets {misplaced}; these belong in the machine config"
            )
        return fields


def load_context(
    rig_name: str | None = None,
    config: Path | None = None,
    *,
    registry: dict[str, Any] | None = None,
) -> RigContext:
    """Resolve the rig (named or detected) and read this machine's config."""
    return RigContext(rig=resolve_rig(rig_name, registry=registry), machine=load_machine_config(config_path(config)))
