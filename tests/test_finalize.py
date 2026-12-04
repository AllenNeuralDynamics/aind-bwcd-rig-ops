"""Tests for status and finalize orchestration."""

from pathlib import Path
from typing import Any

from aind_bwcd_rig_ops import finalize
from aind_bwcd_rig_ops.finalize import finalize_session, get_session_status
from aind_bwcd_rig_ops.rigs import RigDefinition


def _behavior_profile(path: Path, *, stage: Path, source_root: Path) -> None:
    path.write_text(
        f"""
modality = "behavior"
stage = "{stage.as_posix()}"
instrument_id = "TEST_INSTRUMENT"
source_root = "{source_root.as_posix()}"
""".strip()
    )


def test_status_reports_present_partials_and_missing_modalities(tmp_path):
    stage = tmp_path / "stage"
    source_root = tmp_path / "source"
    recording_name = "786867_2026-07-08_10-12-00"
    (source_root / recording_name).mkdir(parents=True)
    session_dir = stage / "ecephys_786867_2026-07-08_10-12-00"
    session_dir.mkdir(parents=True)
    partial = session_dir / "partial_ecephys.json"
    partial.write_text("{}")
    profile = tmp_path / "profile.toml"
    _behavior_profile(profile, stage=stage, source_root=source_root)
    rig = RigDefinition("test", "behavior", profile, (source_root,))

    status = get_session_status(rig, subject_id="786867", recording="latest")

    assert status.session_dir == session_dir
    assert status.partials == (partial,)
    assert status.acquisition_json is None
    assert status.missing_modalities == ("behavior",)


def test_finalize_merges_available_partials(monkeypatch, tmp_path):
    stage = tmp_path / "stage"
    source_root = tmp_path / "source"
    recording_name = "786867_2026-07-08_10-12-00"
    (source_root / recording_name).mkdir(parents=True)
    session_dir = stage / "ecephys_786867_2026-07-08_10-12-00"
    session_dir.mkdir(parents=True)
    (session_dir / "partial_ecephys.json").write_text("{}")
    profile = tmp_path / "profile.toml"
    _behavior_profile(profile, stage=stage, source_root=source_root)
    rig = RigDefinition("test", "behavior", profile, (source_root,))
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
        rig,
        subject_id="786867",
        recording="latest",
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
