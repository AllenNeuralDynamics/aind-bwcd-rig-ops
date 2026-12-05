"""Shared fixtures: a rig context built entirely under ``tmp_path``."""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from aind_bwcd_rig_ops.context import RigContext
from aind_bwcd_rig_ops.machine import load_machine_config
from aind_bwcd_rig_ops.rigs import Modality, RigDefinition

INSTRUMENT_ID = "323_EPHYS2-VR_20261204"

MakeContext = Callable[..., RigContext]


def write_machine_config(
    path: Path,
    *,
    roots: Sequence[Path],
    instrument_json: Path,
    rig_config: Path | None = None,
    insertions_dir: Path | None = None,
) -> Path:
    """Write a machine config TOML naming the given paths."""
    lines = [f'instrument_json = "{instrument_json.as_posix()}"']
    if rig_config is not None:
        lines.append(f'rig_config = "{rig_config.as_posix()}"')
    if insertions_dir is not None:
        lines.append(f'insertions_dir = "{insertions_dir.as_posix()}"')
    for index, root in enumerate(roots, start=1):
        lines += ["", "[[recording_roots]]", f'name = "root{index}"', f'path = "{root.as_posix()}"']
    path.write_text("\n".join(lines) + "\n")
    return path


@pytest.fixture
def make_context(tmp_path: Path) -> MakeContext:
    """Return a factory for a rig context whose profile, instrument and roots all live in ``tmp_path``."""

    def factory(
        modality: Modality = "behavior",
        roots: Sequence[Path] | None = None,
        *,
        stage: Path | None = None,
        profile_extra: str = "",
    ) -> RigContext:
        roots = [tmp_path / "recordings"] if roots is None else list(roots)
        stage = tmp_path / "stage" if stage is None else stage
        profile = tmp_path / f"{modality}_profile.toml"
        profile.write_text(f'modality = "{modality}"\nstage = "{stage.as_posix()}"\n{profile_extra}')

        instrument_json = tmp_path / "instrument.json"
        instrument_json.write_text(json.dumps({"instrument_id": INSTRUMENT_ID}))
        rig_config = None
        if modality == "ecephys":
            rig_config = tmp_path / "rig_config.json"
            rig_config.write_text("{}")

        config = write_machine_config(
            tmp_path / "rig.toml", roots=roots, instrument_json=instrument_json, rig_config=rig_config
        )
        rig = RigDefinition("test-rig", modality, profile)
        return RigContext(rig=rig, machine=load_machine_config(config))

    return factory
