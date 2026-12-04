"""Recording discovery for configured rig roots."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from aind_bwcd_rig_ops.rigs import RigDefinition


@dataclass(frozen=True)
class RecordingCandidate:
    """One selectable recording folder.

    ``path`` is the newest representative path. ``paths`` contains every
    configured root path that contributed the same recording folder name.
    """

    name: str
    path: Path
    modified_at: datetime
    paths: tuple[Path, ...] = ()


def list_recordings(rig: RigDefinition) -> list[RecordingCandidate]:
    """List recording folders newest first, deduplicated by folder name."""
    grouped: dict[str, list[Path]] = {}

    for root in rig.recording_roots:
        if not root.exists():
            continue
        for pattern in rig.recording_globs:
            for path in root.glob(pattern):
                if path.is_dir():
                    grouped.setdefault(path.name, []).append(path)

    candidates = [_candidate_from_paths(name, tuple(paths)) for name, paths in grouped.items()]
    return sorted(candidates, key=lambda candidate: (candidate.modified_at, candidate.name), reverse=True)


def resolve_recording(rig: RigDefinition, selector: str) -> RecordingCandidate:
    """Resolve ``latest``, a folder name, or an existing path to a recording."""
    if selector == "latest":
        recordings = list_recordings(rig)
        if not recordings:
            raise FileNotFoundError(f"no recordings found for rig {rig.name!r}")
        return recordings[0]

    selected_path = Path(selector).expanduser()
    if selected_path.exists():
        if not selected_path.is_dir():
            raise NotADirectoryError(f"recording path is not a directory: {selected_path}")
        return _candidate_from_paths(selected_path.name, (selected_path,))

    matches = tuple(root / selector for root in rig.recording_roots if (root / selector).is_dir())
    if matches:
        return _candidate_from_paths(selector, matches)

    raise FileNotFoundError(f"recording {selector!r} not found for rig {rig.name!r}")


def _candidate_from_paths(name: str, paths: tuple[Path, ...]) -> RecordingCandidate:
    if not paths:
        raise ValueError("candidate requires at least one path")

    newest = max(paths, key=_mtime)
    return RecordingCandidate(
        name=name,
        path=newest,
        modified_at=datetime.fromtimestamp(_mtime(newest), tz=UTC).astimezone(),
        paths=paths,
    )


def _mtime(path: Path) -> float:
    return path.stat().st_mtime
