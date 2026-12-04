"""Thin wrappers around :mod:`aind_acquisition_builder`."""

from __future__ import annotations

from pathlib import Path

from aind_acquisition_builder.profiles import load_profile
from aind_acquisition_builder.push import PushResult, push_recording

from aind_bwcd_rig_ops.discovery import resolve_recording
from aind_bwcd_rig_ops.rigs import RigDefinition


def push_rig_recording(
    rig: RigDefinition,
    *,
    subject_id: str,
    recording: str,
    dry_run: bool = False,
    start_time: str | None = None,
    window_hours: float = 2.0,
    insertions: Path | None = None,
) -> PushResult:
    """Push one rig recording through ``aind-acquisition-builder``."""
    profile = load_profile(rig.builder_profile)
    candidate = resolve_recording(rig, recording)
    return push_recording(
        profile,
        subject_id=subject_id,
        recording=candidate.name,
        start_time=start_time,
        window_hours=window_hours,
        dry_run=dry_run,
        insertions=insertions,
    )
