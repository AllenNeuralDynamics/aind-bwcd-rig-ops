"""Read-only view of what has landed in a staged session folder."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from aind_acquisition_builder.metadata import SESSION_METADATA_DIR, MetadataFile, find_metadata_files
from aind_acquisition_builder.push import parse_start_time
from aind_acquisition_builder.rendezvous import preview_session_dir

from aind_bwcd_rig_ops.context import RigContext
from aind_bwcd_rig_ops.discovery import RecordingCandidate


@dataclass(frozen=True)
class SessionStatus:
    """What is in the session folder a recording would join."""

    session_dir: Path | None
    modalities: tuple[str, ...]
    """Modality folders present, e.g. ``ecephys``; one appears once its rig has pushed."""

    missing_modalities: tuple[str, ...]
    metadata_files: tuple[MetadataFile, ...]
    """Core metadata files in the session's ``metadata-dir/``, v1 or v2; nothing assumes any is present or complete."""

    message: str | None = None


def get_session_status(
    context: RigContext,
    candidate: RecordingCandidate,
    *,
    subject_id: str,
    start_time: str | None = None,
    peer_lead_minutes: float | None = None,
    peer_lag_minutes: float | None = None,
) -> SessionStatus:
    """Find the session folder this recording joins and summarize its contents."""
    profile = context.builder_profile()
    expected = context.rig.expected_modalities
    try:
        resolved_start_time = parse_start_time(start_time, recording=candidate.name, subject_id=subject_id)
    except ValueError as exc:
        return SessionStatus(None, (), expected, (), message=str(exc))

    session_dir = preview_session_dir(
        profile.stage,
        subject_id=subject_id,
        start_time=resolved_start_time,
        peer_lead_minutes=(profile.peer_lead_minutes if peer_lead_minutes is None else peer_lead_minutes),
        peer_lag_minutes=(profile.peer_lag_minutes if peer_lag_minutes is None else peer_lag_minutes),
        platform=profile.platform,
    )
    if not session_dir.is_dir():
        return SessionStatus(session_dir, (), expected, (), message="no rig has pushed this session yet")

    present = tuple(
        sorted(path.name for path in session_dir.iterdir() if path.is_dir() and path.name != SESSION_METADATA_DIR)
    )
    return SessionStatus(
        session_dir=session_dir,
        modalities=present,
        missing_modalities=tuple(modality for modality in expected if modality not in present),
        metadata_files=tuple(
            sorted(find_metadata_files([session_dir / SESSION_METADATA_DIR]), key=lambda item: item.name)
        ),
    )
