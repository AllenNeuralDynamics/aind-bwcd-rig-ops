"""Tyro CLI for BWCD rig operations."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import tyro

from aind_bwcd_rig_ops.builder import push_rig_recording
from aind_bwcd_rig_ops.discovery import list_recordings, resolve_recording
from aind_bwcd_rig_ops.finalize import finalize_session, get_session_status
from aind_bwcd_rig_ops.preflight import run_preflight
from aind_bwcd_rig_ops.rigs import list_rigs, resolve_rig


@dataclass(frozen=True)
class Rigs:
    """List configured rigs."""

    def run(self) -> int:
        """Run the command."""
        for rig in list_rigs():
            print(f"{rig.name}\t{rig.modality}\t{rig.computer_id or '-'}\t{rig.builder_profile}")
        return 0


@dataclass(frozen=True)
class Preflight:
    """Check local paths for one rig."""

    warn_only: bool = False
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""

    def run(self) -> int:
        """Run the command."""
        rig = resolve_rig(self.rig)
        results = run_preflight(rig)
        for result in results:
            prefix = "OK" if result.ok else "FAIL"
            print(f"{prefix} {result.name}: {result.message}")

        failed = [result for result in results if not result.ok]
        return 0 if self.warn_only or not failed else 1


@dataclass(frozen=True)
class Recordings:
    """List discovered recordings for one rig."""

    limit: int = 10
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""

    def run(self) -> int:
        """Run the command."""
        rig = resolve_rig(self.rig)
        recordings = list_recordings(rig)
        for candidate in recordings[: self.limit]:
            paths = ", ".join(str(path) for path in candidate.paths or (candidate.path,))
            print(f"{candidate.modified_at.isoformat()}\t{candidate.name}\t{paths}")
        return 0


@dataclass(frozen=True)
class Push:
    """Push one rig recording into a staged acquisition session."""

    subject: str
    recording: str = "latest"
    dry_run: bool = False
    start_time: str | None = None
    peer_lead_minutes: float | None = None
    peer_lag_minutes: float | None = None
    insertions: Path | None = None
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""

    def run(self) -> int:
        """Run the command."""
        rig = resolve_rig(self.rig)
        result = push_rig_recording(
            rig,
            subject_id=self.subject,
            recording=self.recording,
            dry_run=self.dry_run,
            start_time=self.start_time,
            peer_lead_minutes=self.peer_lead_minutes,
            peer_lag_minutes=self.peer_lag_minutes,
            insertions=self.insertions,
        )
        print(f"Session: {result.session_dir}")
        print(result.plan_text)
        if result.partial_path is not None:
            print(f"Partial: {result.partial_path}")
        return 0


@dataclass(frozen=True)
class Status:
    """Summarize partial metadata state for one recording."""

    subject: str
    recording: str = "latest"
    start_time: str | None = None
    peer_lead_minutes: float | None = None
    peer_lag_minutes: float | None = None
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""

    def run(self) -> int:
        """Run the command."""
        rig = resolve_rig(self.rig)
        candidate = resolve_recording(rig, self.recording)
        status = get_session_status(
            rig,
            subject_id=self.subject,
            recording=self.recording,
            start_time=self.start_time,
            peer_lead_minutes=self.peer_lead_minutes,
            peer_lag_minutes=self.peer_lag_minutes,
        )
        print(f"Rig: {rig.name}")
        print(f"Recording: {candidate.name}")
        if status.session_dir is None:
            print(f"Session: unknown ({status.message})")
            return 1

        print(f"Session: {status.session_dir}")
        if status.partials:
            for partial in status.partials:
                print(f"Partial: {partial}")
        else:
            print("Partials: none")

        acquisition = status.acquisition_json if status.acquisition_json is not None else "missing"
        print(f"Acquisition: {acquisition}")
        missing = ", ".join(status.missing_modalities) if status.missing_modalities else "none"
        print(f"Missing modalities: {missing}")
        return 0


@dataclass(frozen=True)
class Finalize:
    """Merge available partial metadata files into acquisition.json."""

    subject: str
    recording: str = "latest"
    acquisition_type: str = "Ephys + Behavior"
    start_time: str | None = None
    peer_lead_minutes: float | None = None
    peer_lag_minutes: float | None = None
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""

    def run(self) -> int:
        """Run the command."""
        rig = resolve_rig(self.rig)
        out = finalize_session(
            rig,
            subject_id=self.subject,
            recording=self.recording,
            acquisition_type=self.acquisition_type,
            start_time=self.start_time,
            peer_lead_minutes=self.peer_lead_minutes,
            peer_lag_minutes=self.peer_lag_minutes,
        )
        print(f"Wrote: {out}")
        return 0


Command = Rigs | Preflight | Recordings | Push | Status | Finalize


def main(argv: Sequence[str] | None = None) -> None:
    """CLI entry point."""
    command = tyro.cli(cast(Any, Command), args=argv)
    code = command.run()
    if code:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
