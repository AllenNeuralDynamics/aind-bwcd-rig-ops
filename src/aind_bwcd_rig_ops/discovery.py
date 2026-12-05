"""Recording discovery for configured rig roots."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from aind_bwcd_rig_ops.context import RigContext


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


def list_recordings(context: RigContext) -> list[RecordingCandidate]:
    """List recording folders newest first, deduplicated by folder name."""
    grouped: dict[str, list[Path]] = {}

    for root in context.recording_roots:
        if not root.exists():
            continue
        for pattern in context.rig.recording_globs:
            for path in root.glob(pattern):
                if path.is_dir():
                    grouped.setdefault(path.name, []).append(path)

    candidates = [_candidate_from_paths(name, tuple(paths)) for name, paths in grouped.items()]
    return sorted(candidates, key=lambda candidate: (candidate.modified_at, candidate.name), reverse=True)


def is_positional(selector: str) -> bool:
    """Whether *selector* picks a recording by where it sits in the list, which shifts as recordings arrive."""
    return selector == "latest" or selector.isdecimal()


def resolve_recording(context: RigContext, selector: str) -> RecordingCandidate:
    """Resolve ``latest``, a list position, a folder name, or an existing path to a recording.

    A position counts from 1 in the newest-first order :func:`list_recordings` returns, so ``1`` is ``latest``.
    """
    rig = context.rig
    if is_positional(selector):
        recordings = list_recordings(context)
        if not recordings:
            raise FileNotFoundError(f"no recordings found for rig {rig.name!r}")
        position = 1 if selector == "latest" else int(selector)
        if not 1 <= position <= len(recordings):
            raise ValueError(f"recording position {position} is out of range; there are {len(recordings)} recordings")
        return recordings[position - 1]

    selected_path = Path(selector).expanduser()
    if selected_path.exists():
        if not selected_path.is_dir():
            raise NotADirectoryError(f"recording path is not a directory: {selected_path}")
        return _candidate_from_paths(selected_path.name, (selected_path,))

    matches = tuple(root / selector for root in context.recording_roots if (root / selector).is_dir())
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
