"""Read-only status and acquisition merge orchestration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from aind_acquisition_builder.io import ACQUISITION_FILENAME, PARTIAL_GLOB, read_partials, write_acquisition
from aind_acquisition_builder.merge import merge_acquisition
from aind_acquisition_builder.profiles import load_profile
from aind_acquisition_builder.push import parse_start_time
from aind_acquisition_builder.rendezvous import preview_session_dir

from aind_bwcd_rig_ops.discovery import resolve_recording
from aind_bwcd_rig_ops.rigs import RigDefinition


@dataclass(frozen=True)
class SessionStatus:
    """Read-only state for a staged acquisition session."""

    session_dir: Path | None
    partials: tuple[Path, ...]
    acquisition_json: Path | None
    missing_modalities: tuple[str, ...]
    message: str | None = None


def get_session_status(
    rig: RigDefinition,
    *,
    subject_id: str,
    recording: str,
    start_time: str | None = None,
    peer_lead_minutes: float | None = None,
    peer_lag_minutes: float | None = None,
) -> SessionStatus:
    """Resolve the expected session directory and summarize its metadata files."""
    session_dir, message = _preview_session_dir(
        rig,
        subject_id=subject_id,
        recording=recording,
        start_time=start_time,
        peer_lead_minutes=peer_lead_minutes,
        peer_lag_minutes=peer_lag_minutes,
    )
    if session_dir is None:
        return SessionStatus(
            session_dir=None,
            partials=(),
            acquisition_json=None,
            missing_modalities=tuple(rig.expected_partial_modalities),
            message=message,
        )

    partials = tuple(sorted(session_dir.glob(PARTIAL_GLOB))) if session_dir.exists() else ()
    acquisition_json = session_dir / ACQUISITION_FILENAME
    present_acquisition = acquisition_json if acquisition_json.exists() else None
    missing = tuple(
        modality
        for modality in rig.expected_partial_modalities
        if not (session_dir / f"partial_{modality}.json").exists()
    )

    return SessionStatus(
        session_dir=session_dir,
        partials=partials,
        acquisition_json=present_acquisition,
        missing_modalities=missing,
        message=message,
    )


def finalize_session(
    rig: RigDefinition,
    *,
    subject_id: str,
    recording: str,
    acquisition_type: str,
    start_time: str | None = None,
    peer_lead_minutes: float | None = None,
    peer_lag_minutes: float | None = None,
) -> Path:
    """Merge available partial metadata files into ``acquisition.json``."""
    status = get_session_status(
        rig,
        subject_id=subject_id,
        recording=recording,
        start_time=start_time,
        peer_lead_minutes=peer_lead_minutes,
        peer_lag_minutes=peer_lag_minutes,
    )
    if status.session_dir is None:
        raise ValueError(status.message or "could not infer session directory")
    if not status.session_dir.exists():
        raise FileNotFoundError(f"session directory does not exist: {status.session_dir}")

    partials = read_partials(status.session_dir)
    if not partials:
        raise ValueError(f"no partial metadata files found in {status.session_dir}")

    acquisition = merge_acquisition(partials, acquisition_type=acquisition_type)
    return write_acquisition(status.session_dir, acquisition)


def _preview_session_dir(
    rig: RigDefinition,
    *,
    subject_id: str,
    recording: str,
    start_time: str | None,
    peer_lead_minutes: float | None,
    peer_lag_minutes: float | None,
) -> tuple[Path | None, str | None]:
    profile = load_profile(rig.builder_profile)
    candidate = resolve_recording(rig, recording)
    try:
        resolved_start_time = parse_start_time(start_time, recording=candidate.name, subject_id=subject_id)
    except ValueError as exc:
        return None, str(exc)

    return (
        preview_session_dir(
            profile.stage,
            subject_id=subject_id,
            start_time=resolved_start_time,
            peer_lead_minutes=(profile.peer_lead_minutes if peer_lead_minutes is None else peer_lead_minutes),
            peer_lag_minutes=(profile.peer_lag_minutes if peer_lag_minutes is None else peer_lag_minutes),
        ),
        None,
    )
