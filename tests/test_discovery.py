"""Tests for recording discovery."""

import os
from pathlib import Path

import pytest

from aind_bwcd_rig_ops.discovery import is_positional, list_recordings, resolve_recording


def _touch_dir(path: Path, mtime: float) -> None:
    path.mkdir(parents=True)
    os.utime(path, (mtime, mtime))


def test_list_recordings_sorts_newest_first_and_deduplicates_roots(make_context, tmp_path):
    root_a = tmp_path / "a"
    root_b = tmp_path / "b"
    _touch_dir(root_a / "786867_2026-07-08_10-00-00", 10)
    _touch_dir(root_b / "786867_2026-07-08_10-00-00", 30)
    _touch_dir(root_a / "786867_2026-07-08_09-00-00", 20)
    context = make_context("ecephys", [root_a, root_b])

    recordings = list_recordings(context)

    assert [recording.name for recording in recordings] == [
        "786867_2026-07-08_10-00-00",
        "786867_2026-07-08_09-00-00",
    ]
    assert recordings[0].path == root_b / "786867_2026-07-08_10-00-00"
    assert set(recordings[0].paths) == {
        root_a / "786867_2026-07-08_10-00-00",
        root_b / "786867_2026-07-08_10-00-00",
    }


def test_list_recordings_skips_a_missing_root(make_context, tmp_path):
    root = tmp_path / "present"
    _touch_dir(root / "rec", 10)
    context = make_context("ecephys", [tmp_path / "unplugged-drive", root])

    assert [recording.name for recording in list_recordings(context)] == ["rec"]


def test_resolve_latest(make_context, tmp_path):
    root = tmp_path / "root"
    _touch_dir(root / "old", 10)
    _touch_dir(root / "new", 20)

    assert resolve_recording(make_context("behavior", [root]), "latest").name == "new"


def test_resolve_by_position_counts_from_one_newest_first(make_context, tmp_path):
    root = tmp_path / "root"
    _touch_dir(root / "oldest", 10)
    _touch_dir(root / "middle", 20)
    _touch_dir(root / "newest", 30)
    context = make_context("behavior", [root])

    assert [resolve_recording(context, position).name for position in ("1", "2", "3")] == [
        "newest",
        "middle",
        "oldest",
    ]


@pytest.mark.parametrize("position", ["0", "3"])
def test_resolve_rejects_a_position_outside_the_list(make_context, tmp_path, position):
    root = tmp_path / "root"
    _touch_dir(root / "a", 10)
    _touch_dir(root / "b", 20)

    with pytest.raises(ValueError, match="there are 2 recordings"):
        resolve_recording(make_context("behavior", [root]), position)


def test_resolve_with_no_recordings_says_so(make_context, tmp_path):
    with pytest.raises(FileNotFoundError, match="no recordings found"):
        resolve_recording(make_context("behavior", [tmp_path / "empty"]), "latest")


def test_resolve_explicit_folder_name_across_roots(make_context, tmp_path):
    root_a = tmp_path / "a"
    root_b = tmp_path / "b"
    _touch_dir(root_a / "rec", 10)
    _touch_dir(root_b / "rec", 20)

    candidate = resolve_recording(make_context("ecephys", [root_a, root_b]), "rec")

    assert candidate.name == "rec"
    assert candidate.path == root_b / "rec"
    assert set(candidate.paths) == {root_a / "rec", root_b / "rec"}


def test_resolve_explicit_path(make_context, tmp_path):
    recording = tmp_path / "recording"
    recording.mkdir()

    candidate = resolve_recording(make_context("behavior", [tmp_path / "root"]), str(recording))

    assert candidate.name == "recording"
    assert candidate.path == recording


@pytest.mark.parametrize(("selector", "expected"), [("latest", True), ("2", True), ("786867_2026-07-08", False)])
def test_is_positional(selector, expected):
    assert is_positional(selector) is expected
