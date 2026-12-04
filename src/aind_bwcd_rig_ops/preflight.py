"""Local rig preflight checks."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from aind_bwcd_rig_ops.discovery import list_recordings
from aind_bwcd_rig_ops.rigs import RigDefinition


@dataclass(frozen=True)
class CheckResult:
    """Result for one preflight check."""

    name: str
    ok: bool
    message: str


def run_preflight(rig: RigDefinition) -> tuple[CheckResult, ...]:
    """Run local path and configuration checks for a rig."""
    results: list[CheckResult] = [
        _path_check("builder profile", rig.builder_profile, expected_kind="file"),
    ]

    for root in rig.recording_roots:
        results.append(_path_check("recording root", root, expected_kind="directory"))

    for path in rig.expected_paths:
        results.append(_path_check("expected path", path))

    recordings = list_recordings(rig)
    if recordings:
        results.append(CheckResult("recordings", True, f"found {len(recordings)} recording(s)"))
    else:
        results.append(CheckResult("recordings", True, "WARNING: no recordings found"))

    return tuple(results)


def _path_check(name: str, path: Path, *, expected_kind: str | None = None) -> CheckResult:
    if not path.exists():
        return CheckResult(name, False, f"missing: {path}")

    if expected_kind == "file" and not path.is_file():
        return CheckResult(name, False, f"not a file: {path}")

    if expected_kind == "directory" and not path.is_dir():
        return CheckResult(name, False, f"not a directory: {path}")

    return CheckResult(name, True, f"found: {path}")
