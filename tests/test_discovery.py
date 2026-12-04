"""Tests for recording discovery."""

import os
from pathlib import Path

from aind_bwcd_rig_ops.discovery import list_recordings, resolve_recording
from aind_bwcd_rig_ops.rigs import RigDefinition


def _touch_dir(path: Path, mtime: float) -> None:
    path.mkdir(parents=True)
    os.utime(path, (mtime, mtime))


def test_list_recordings_sorts_newest_first_and_deduplicates_roots(tmp_path):
    root_a = tmp_path / "a"
    root_b = tmp_path / "b"
    _touch_dir(root_a / "786867_2026-07-08_10-00-00", 10)
    _touch_dir(root_b / "786867_2026-07-08_10-00-00", 30)
    _touch_dir(root_a / "786867_2026-07-08_09-00-00", 20)
    rig = RigDefinition(
        name="test",
        modality="ecephys",
        builder_profile=tmp_path / "profile.toml",
        recording_roots=(root_a, root_b),
    )

    recordings = list_recordings(rig)

    assert [recording.name for recording in recordings] == [
        "786867_2026-07-08_10-00-00",
        "786867_2026-07-08_09-00-00",
    ]
    assert recordings[0].path == root_b / "786867_2026-07-08_10-00-00"
    assert set(recordings[0].paths) == {
        root_a / "786867_2026-07-08_10-00-00",
        root_b / "786867_2026-07-08_10-00-00",
    }


def test_resolve_latest(tmp_path):
    root = tmp_path / "root"
    _touch_dir(root / "old", 10)
    _touch_dir(root / "new", 20)
    rig = RigDefinition("test", "behavior", tmp_path / "profile.toml", (root,))

    candidate = resolve_recording(rig, "latest")

    assert candidate.name == "new"


def test_resolve_explicit_folder_name_across_roots(tmp_path):
    root_a = tmp_path / "a"
    root_b = tmp_path / "b"
    _touch_dir(root_a / "rec", 10)
    _touch_dir(root_b / "rec", 20)
    rig = RigDefinition("test", "ecephys", tmp_path / "profile.toml", (root_a, root_b))

    candidate = resolve_recording(rig, "rec")

    assert candidate.name == "rec"
    assert candidate.path == root_b / "rec"
    assert set(candidate.paths) == {root_a / "rec", root_b / "rec"}


def test_resolve_explicit_path(tmp_path):
    recording = tmp_path / "recording"
    recording.mkdir()
    rig = RigDefinition("test", "behavior", tmp_path / "profile.toml", (tmp_path / "root",))

    candidate = resolve_recording(rig, str(recording))

    assert candidate.name == "recording"
    assert candidate.path == recording
