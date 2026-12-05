"""Tests for local preflight checks."""

from aind_bwcd_rig_ops.preflight import run_preflight


def _by_name(results):
    return {result.name: result for result in results}


def test_preflight_passes_on_a_complete_machine(make_context, tmp_path):
    (tmp_path / "recordings" / "rec").mkdir(parents=True)
    context = make_context("ecephys")

    results = _by_name(run_preflight(context.rig, context.machine.path))

    assert all(result.ok for result in results.values()), results
    assert "323_EPHYS2-VR_20261204" in results["instrument"].message
    assert results["recordings"].message == "found 1 recording(s)"


def test_preflight_reports_a_missing_machine_config_and_stops(make_context, tmp_path):
    context = make_context("behavior")

    results = _by_name(run_preflight(context.rig, tmp_path / "absent.toml"))

    assert not results["machine config"].ok
    assert "recordings" not in results


def test_preflight_reports_each_missing_path(make_context, tmp_path):
    context = make_context("ecephys", [tmp_path / "missing-root"])
    context.machine.instrument_json.unlink()
    context.machine.rig_config.unlink()

    results = _by_name(run_preflight(context.rig, context.machine.path))

    assert not results["recording root root1"].ok
    assert not results["instrument"].ok
    assert not results["rig config"].ok
    assert not results["builder profile assembly"].ok


def test_preflight_reports_a_missing_builder_profile(make_context):
    context = make_context("behavior")
    context.rig.builder_profile.unlink()

    results = _by_name(run_preflight(context.rig, context.machine.path))

    assert not results["builder profile"].ok
    assert not results["builder profile assembly"].ok
