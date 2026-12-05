"""Shared fixtures: a rig context built entirely under ``tmp_path``."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from aind_bwcd_rig_ops.context import RigContext
from aind_bwcd_rig_ops.machine import load_machine_config
from aind_bwcd_rig_ops.rigs import Modality, RigDefinition

MakeContext = Callable[..., RigContext]


def write_machine_config(path: Path, *, roots: Sequence[Path]) -> Path:
    """Write a machine config TOML listing the given recording roots."""
    lines: list[str] = []
    for index, root in enumerate(roots, start=1):
        lines += ["[[recording_roots]]", f'name = "root{index}"', f'path = "{root.as_posix()}"', ""]
    path.write_text("\n".join(lines))
    return path


@pytest.fixture
def make_context(tmp_path: Path) -> MakeContext:
    """Return a factory for a rig context whose profile and roots live in ``tmp_path``."""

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

        config = write_machine_config(tmp_path / "rig.toml", roots=roots)
        rig = RigDefinition("test-rig", modality, profile)
        return RigContext(rig=rig, machine=load_machine_config(config))

    return factory
