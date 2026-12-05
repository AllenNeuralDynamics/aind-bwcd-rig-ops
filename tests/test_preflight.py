"""Tests for local preflight checks."""

from aind_bwcd_rig_ops.preflight import run_preflight


def _by_name(results):
    return {result.name: result for result in results}


def test_preflight_passes_on_a_complete_machine(make_context, tmp_path):
    (tmp_path / "recordings" / "rec").mkdir(parents=True)
    (tmp_path / "stage").mkdir()
    context = make_context("ecephys")

    results = _by_name(run_preflight(context.rig, context.machine.path))

    assert all(result.ok for result in results.values()), results
    assert results["recordings"].message == "found 1 recording(s)"


def test_preflight_reports_an_unreachable_stage(make_context):
    context = make_context("behavior")

    results = _by_name(run_preflight(context.rig, context.machine.path))

    assert not results["stage"].ok


def test_preflight_reports_a_missing_machine_config_and_stops(make_context, tmp_path):
    context = make_context("behavior")

    results = _by_name(run_preflight(context.rig, tmp_path / "absent.toml"))

    assert not results["machine config"].ok
    assert "recordings" not in results


def test_preflight_reports_each_missing_root(make_context, tmp_path):
    context = make_context("ecephys", [tmp_path / "missing-d", tmp_path / "missing-e"])

    results = _by_name(run_preflight(context.rig, context.machine.path))

    assert not results["recording root root1"].ok
    assert not results["recording root root2"].ok


def test_preflight_reports_a_missing_builder_profile(make_context):
    context = make_context("behavior")
    context.rig.builder_profile.unlink()

    results = _by_name(run_preflight(context.rig, context.machine.path))

    assert not results["builder profile"].ok
    assert not results["builder profile assembly"].ok
