"""A rig as run on this machine: its packaged settings joined with the machine config."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from aind_acquisition_builder.profiles import RigProfile, parse_profile

from aind_bwcd_rig_ops.machine import MachineConfig, config_path, load_machine_config
from aind_bwcd_rig_ops.rigs import RigDefinition, resolve_rig

MACHINE_FIELDS = frozenset({"source_root", "source_roots"})
"""Builder profile fields that only the machine config may supply."""

METADATA_FIELDS = frozenset({"instrument_id", "rig_config", "insertions", "insertions_dir", "parser"})
"""Builder profile fields used only to generate metadata, which rig ops never does."""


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
        """Assemble the acquisition-builder profile from the packaged settings and this machine's roots."""
        fields = self.shared_settings()
        roots = self.machine.recording_roots
        if self.rig.modality == "behavior":
            if len(roots) != 1:
                raise ValueError(
                    f"behavior rig {self.rig.name!r} records under exactly one root, but {self.machine.path} lists "
                    f"{len(roots)}"
                )
            fields["source_root"] = str(roots[0].path)
        else:
            fields["source_roots"] = [{"name": root.name, "path": str(root.path)} for root in roots]
        return parse_profile(fields)

    def shared_settings(self) -> dict[str, Any]:
        """Read the packaged profile, refusing machine paths and metadata-only fields."""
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
        unused = sorted(METADATA_FIELDS & fields.keys())
        if unused:
            raise ValueError(
                f"packaged profile {self.rig.builder_profile} sets {unused}, which only metadata generation reads; "
                "rig ops moves files and generates no metadata"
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
