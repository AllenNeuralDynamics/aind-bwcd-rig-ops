"""Tests for status and finalize orchestration."""

from pathlib import Path
from typing import Any

from aind_bwcd_rig_ops import finalize
from aind_bwcd_rig_ops.discovery import resolve_recording
from aind_bwcd_rig_ops.finalize import finalize_session, get_session_status


def test_status_reports_present_partials_and_missing_modalities(make_context, tmp_path):
    stage = tmp_path / "stage"
    source_root = tmp_path / "source"
    recording_name = "786867_2026-07-08_10-12-00"
    (source_root / recording_name).mkdir(parents=True)
    session_dir = stage / "ecephys_786867_2026-07-08_10-12-00"
    session_dir.mkdir(parents=True)
    partial = session_dir / "partial_ecephys.json"
    partial.write_text("{}")
    context = make_context("behavior", [source_root], stage=stage)
    candidate = resolve_recording(context, "latest")

    status = get_session_status(context, candidate, subject_id="786867")

    assert status.session_dir == session_dir
    assert status.partials == (partial,)
    assert status.acquisition_json is None
    assert status.missing_modalities == ("behavior",)


def test_finalize_merges_available_partials(monkeypatch, make_context, tmp_path):
    stage = tmp_path / "stage"
    source_root = tmp_path / "source"
    recording_name = "786867_2026-07-08_10-12-00"
    (source_root / recording_name).mkdir(parents=True)
    session_dir = stage / "ecephys_786867_2026-07-08_10-12-00"
    session_dir.mkdir(parents=True)
    (session_dir / "partial_ecephys.json").write_text("{}")
    context = make_context("behavior", [source_root], stage=stage)
    candidate = resolve_recording(context, "latest")
    captured: dict[str, Any] = {}

    def fake_read_partials(path: Path) -> list[str]:
        captured["read_path"] = path
        return ["partial"]

    def fake_merge_acquisition(partials: list[str], *, acquisition_type: str) -> str:
        captured["partials"] = partials
        captured["acquisition_type"] = acquisition_type
        return "acquisition"

    def fake_write_acquisition(path: Path, acquisition: str) -> Path:
        captured["write_path"] = path
        captured["acquisition"] = acquisition
        return path / "acquisition.json"

    monkeypatch.setattr(finalize, "read_partials", fake_read_partials)
    monkeypatch.setattr(finalize, "merge_acquisition", fake_merge_acquisition)
    monkeypatch.setattr(finalize, "write_acquisition", fake_write_acquisition)

    out = finalize_session(
        context,
        candidate,
        subject_id="786867",
        acquisition_type="Ephys + Behavior",
    )

    assert out == session_dir / "acquisition.json"
    assert captured == {
        "read_path": session_dir,
        "partials": ["partial"],
        "acquisition_type": "Ephys + Behavior",
        "write_path": session_dir,
        "acquisition": "acquisition",
    }
