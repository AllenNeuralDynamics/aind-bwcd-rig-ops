"""Tests for the acquisition-builder wrapper."""

from pathlib import Path
from typing import Any

from aind_bwcd_rig_ops import builder
from aind_bwcd_rig_ops.builder import push_rig_recording
from aind_bwcd_rig_ops.rigs import RigDefinition


def test_push_wrapper_passes_expected_arguments(monkeypatch, tmp_path):
    profile_path = tmp_path / "profile.toml"
    profile_path.write_text("modality = 'behavior'\n")
    root = tmp_path / "recordings"
    (root / "786867_2026-07-08_10-12-00").mkdir(parents=True)
    rig = RigDefinition("test", "behavior", profile_path, (root,))
    profile = object()
    captured: dict[str, Any] = {}

    def fake_load_profile(path: Path) -> object:
        captured["profile_path"] = path
        return profile

    def fake_push_recording(profile_arg: object, **kwargs: object) -> str:
        captured["profile"] = profile_arg
        captured.update(kwargs)
        return "result"

    monkeypatch.setattr(builder, "load_profile", fake_load_profile)
    monkeypatch.setattr(builder, "push_recording", fake_push_recording)

    result = push_rig_recording(
        rig,
        subject_id="786867",
        recording="latest",
        dry_run=True,
        start_time="2026-07-08_10-12-00",
        peer_lead_minutes=240,
        peer_lag_minutes=10,
    )

    assert result == "result"
    assert captured["profile_path"] == profile_path
    assert captured["profile"] is profile
    assert captured["subject_id"] == "786867"
    assert captured["recording"] == "786867_2026-07-08_10-12-00"
    assert captured["dry_run"] is True
    assert captured["start_time"] == "2026-07-08_10-12-00"
    assert captured["peer_lead_minutes"] == 240
    assert captured["peer_lag_minutes"] == 10
