"""Tests for local preflight checks."""

from aind_bwcd_rig_ops.preflight import run_preflight
from aind_bwcd_rig_ops.rigs import RigDefinition


def test_preflight_reports_missing_builder_profile(tmp_path):
    root = tmp_path / "root"
    root.mkdir()
    rig = RigDefinition("test", "behavior", tmp_path / "missing.toml", (root,))

    results = run_preflight(rig)

    assert any(result.name == "builder profile" and not result.ok for result in results)


def test_preflight_reports_missing_recording_roots(tmp_path):
    profile = tmp_path / "profile.toml"
    profile.write_text("modality = 'behavior'\n")
    rig = RigDefinition("test", "behavior", profile, (tmp_path / "missing-root",))

    results = run_preflight(rig)

    assert any(result.name == "recording root" and not result.ok for result in results)
