"""Thin wrappers around :mod:`aind_acquisition_builder`."""

from __future__ import annotations

from aind_acquisition_builder.push import PushResult, transfer_recording

from aind_bwcd_rig_ops.context import RigContext
from aind_bwcd_rig_ops.discovery import RecordingCandidate


def push_rig_recording(
    context: RigContext,
    candidate: RecordingCandidate,
    *,
    subject_id: str,
    dry_run: bool = False,
    start_time: str | None = None,
    peer_lead_minutes: float | None = None,
    peer_lag_minutes: float | None = None,
) -> PushResult:
    """Copy an already-chosen recording into its session, so what was confirmed is what gets copied."""
    return transfer_recording(
        context.builder_profile(),
        subject_id=subject_id,
        recording=candidate.name,
        start_time=start_time,
        peer_lead_minutes=peer_lead_minutes,
        peer_lag_minutes=peer_lag_minutes,
        dry_run=dry_run,
    )
