"""Tests for joining packaged rig settings with machine roots."""

from pathlib import Path

import pytest
from aind_acquisition_builder.profiles import BehaviorProfile, EcephysProfile

from aind_bwcd_rig_ops.context import RigContext
from aind_bwcd_rig_ops.machine import load_machine_config
from aind_bwcd_rig_ops.rigs import RigDefinition, get_rig


def test_behavior_profile_takes_its_root_from_the_machine(make_context, tmp_path):
    profile = make_context("behavior", [tmp_path / "beh"]).builder_profile()

    assert isinstance(profile, BehaviorProfile)
    assert profile.source_root == tmp_path / "beh"
    assert profile.stage == tmp_path / "stage"
    assert profile.instrument_id is None


def test_ecephys_profile_keeps_each_root_name(make_context, tmp_path):
    profile = make_context("ecephys", [tmp_path / "d", tmp_path / "e"]).builder_profile()

    assert isinstance(profile, EcephysProfile)
    assert [(root.name, root.root) for root in profile.source_roots] == [
        ("root1", tmp_path / "d"),
        ("root2", tmp_path / "e"),
    ]
    assert profile.rig_config is None


def test_behavior_rejects_more_than_one_root(make_context, tmp_path):
    with pytest.raises(ValueError, match="exactly one root"):
        make_context("behavior", [tmp_path / "a", tmp_path / "b"]).builder_profile()


def test_packaged_profile_may_not_set_machine_roots(make_context):
    context = make_context("behavior", profile_extra='source_root = "D:/typed-by-hand"\n')

    with pytest.raises(ValueError, match="belong in the machine config"):
        context.builder_profile()


@pytest.mark.parametrize("field", ['instrument_id = "X"', 'rig_config = "C:/r.json"', 'parser = "justframes"'])
def test_packaged_profile_may_not_set_metadata_fields(make_context, field):
    context = make_context("ecephys", profile_extra=f"{field}\n")

    with pytest.raises(ValueError, match="generates no metadata"):
        context.builder_profile()


def test_profile_modality_must_match_the_rig(make_context):
    context = make_context("behavior")
    ecephys_rig = RigDefinition("test-rig", "ecephys", context.rig.builder_profile)

    with pytest.raises(ValueError, match="is 'behavior', but rig 'test-rig' is 'ecephys'"):
        RigContext(rig=ecephys_rig, machine=context.machine).builder_profile()


@pytest.mark.parametrize(
    ("rig_name", "example"),
    [("rig323-ephys", "rig323-ephys.rig.toml"), ("rig323-behavior", "rig323-behavior.rig.toml")],
)
def test_packaged_rig323_profiles_assemble_with_the_example_machine_configs(rig_name, example):
    config = Path(__file__).parents[1] / "examples" / example

    profile = RigContext(rig=get_rig(rig_name), machine=load_machine_config(config)).builder_profile()

    assert profile.modality == get_rig(rig_name).modality
    assert str(profile.stage) == r"\\allen\aind\stage\ephys\temp\for-upload"


def test_rig323_behavior_recordings_are_read_as_side_by_side_modality_folders():
    config = Path(__file__).parents[1] / "examples" / "rig323-behavior.rig.toml"

    profile = RigContext(rig=get_rig("rig323-behavior"), machine=load_machine_config(config)).builder_profile()

    assert isinstance(profile, BehaviorProfile)
    assert profile.layout == "modality-folders"
