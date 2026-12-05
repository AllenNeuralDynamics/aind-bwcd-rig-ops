"""Tyro CLI for BWCD rig operations."""

from __future__ import annotations

import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import tyro

from aind_bwcd_rig_ops.builder import push_rig_recording
from aind_bwcd_rig_ops.context import load_context
from aind_bwcd_rig_ops.discovery import RecordingCandidate, is_positional, list_recordings, resolve_recording
from aind_bwcd_rig_ops.finalize import finalize_session, get_session_status
from aind_bwcd_rig_ops.machine import config_path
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
    """Check this machine's config and every path a push depends on."""

    warn_only: bool = False
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""
    config: Path | None = None
    """Machine config file; defaults to $AIND_RIG_OPS_CONFIG, then the standard location."""

    def run(self) -> int:
        """Run the command."""
        results = run_preflight(resolve_rig(self.rig), config_path(self.config))
        for result in results:
            prefix = "OK" if result.ok else "FAIL"
            print(f"{prefix} {result.name}: {result.message}")

        failed = [result for result in results if not result.ok]
        return 0 if self.warn_only or not failed else 1


@dataclass(frozen=True)
class Recordings:
    """List recordings newest first, numbered for 'push --recording <number>'."""

    limit: int = 10
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""
    config: Path | None = None
    """Machine config file; defaults to $AIND_RIG_OPS_CONFIG, then the standard location."""

    def run(self) -> int:
        """Run the command."""
        recordings = list_recordings(load_context(self.rig, self.config))
        for position, candidate in enumerate(recordings[: self.limit], start=1):
            paths = ", ".join(str(path) for path in candidate.paths or (candidate.path,))
            print(f"{position:>3}\t{candidate.modified_at:%Y-%m-%d %H:%M}\t{candidate.name}\t{paths}")
        return 0


@dataclass(frozen=True)
class Push:
    """Push one rig recording into a staged acquisition session."""

    subject: str
    recording: str = "latest"
    """'latest', a number from 'rig-ops recordings', a folder name, or a path."""
    dry_run: bool = False
    yes: bool = False
    """Skip the confirmation asked before pushing a recording picked by 'latest' or by number."""
    start_time: str | None = None
    peer_lead_minutes: float | None = None
    peer_lag_minutes: float | None = None
    insertions: Path | None = None
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""
    config: Path | None = None
    """Machine config file; defaults to $AIND_RIG_OPS_CONFIG, then the standard location."""

    def run(self) -> int:
        """Run the command."""
        context = load_context(self.rig, self.config)
        candidate = resolve_recording(context, self.recording)
        # A number or "latest" names a slot that moves when a recording lands, so show what it resolved to.
        if is_positional(self.recording) and not (self.dry_run or self.yes) and not _confirm_push(candidate):
            return 1

        result = push_rig_recording(
            context,
            candidate,
            subject_id=self.subject,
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
    """'latest', a number from 'rig-ops recordings', a folder name, or a path."""
    start_time: str | None = None
    peer_lead_minutes: float | None = None
    peer_lag_minutes: float | None = None
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""
    config: Path | None = None
    """Machine config file; defaults to $AIND_RIG_OPS_CONFIG, then the standard location."""

    def run(self) -> int:
        """Run the command."""
        context = load_context(self.rig, self.config)
        candidate = resolve_recording(context, self.recording)
        status = get_session_status(
            context,
            candidate,
            subject_id=self.subject,
            start_time=self.start_time,
            peer_lead_minutes=self.peer_lead_minutes,
            peer_lag_minutes=self.peer_lag_minutes,
        )
        print(f"Rig: {context.rig.name}")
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
    """'latest', a number from 'rig-ops recordings', a folder name, or a path."""
    acquisition_type: str = "Ephys + Behavior"
    start_time: str | None = None
    peer_lead_minutes: float | None = None
    peer_lag_minutes: float | None = None
    rig: str | None = None
    """Rig to act on; detected from this machine when omitted."""
    config: Path | None = None
    """Machine config file; defaults to $AIND_RIG_OPS_CONFIG, then the standard location."""

    def run(self) -> int:
        """Run the command."""
        context = load_context(self.rig, self.config)
        out = finalize_session(
            context,
            resolve_recording(context, self.recording),
            subject_id=self.subject,
            acquisition_type=self.acquisition_type,
            start_time=self.start_time,
            peer_lead_minutes=self.peer_lead_minutes,
            peer_lag_minutes=self.peer_lag_minutes,
        )
        print(f"Wrote: {out}")
        return 0


Command = Rigs | Preflight | Recordings | Push | Status | Finalize


def _interactive() -> bool:
    return sys.stdin.isatty()


def _confirm_push(candidate: RecordingCandidate) -> bool:
    print(f"Recording: {candidate.name}")
    for path in candidate.paths or (candidate.path,):
        print(f"  {path}")
    print(f"Modified:  {candidate.modified_at:%Y-%m-%d %H:%M:%S}")
    if not _interactive():
        print("Not pushing: no terminal to confirm on. Pass --yes, or name the recording.", file=sys.stderr)
        return False
    return input("Push this recording? [y/N] ").strip().casefold() in {"y", "yes"}


def main(argv: Sequence[str] | None = None) -> None:
    """CLI entry point."""
    command = tyro.cli(cast(Any, Command), args=argv)
    try:
        code = command.run()
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    if code:
        raise SystemExit(code)


if __name__ == "__main__":
    main()
