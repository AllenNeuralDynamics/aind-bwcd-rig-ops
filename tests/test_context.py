"""Tests for joining packaged rig settings with machine paths."""

import json
from pathlib import Path

import pytest
from aind_acquisition_builder.profiles import BehaviorProfile, EcephysProfile

from aind_bwcd_rig_ops.context import RigContext
from aind_bwcd_rig_ops.machine import load_machine_config
from aind_bwcd_rig_ops.rigs import get_rig
from tests.conftest import INSTRUMENT_ID, write_machine_config


def test_behavior_profile_takes_its_root_and_instrument_from_the_machine(make_context, tmp_path):
    context = make_context("behavior", [tmp_path / "beh"])

    profile = context.builder_profile()

    assert isinstance(profile, BehaviorProfile)
    assert profile.instrument_id == INSTRUMENT_ID
    assert profile.source_root == tmp_path / "beh"
    assert profile.stage == tmp_path / "stage"


def test_ecephys_profile_keeps_each_root_name(make_context, tmp_path):
    context = make_context("ecephys", [tmp_path / "d", tmp_path / "e"])

    profile = context.builder_profile()

    assert isinstance(profile, EcephysProfile)
    assert [(root.name, root.root) for root in profile.source_roots] == [
        ("root1", tmp_path / "d"),
        ("root2", tmp_path / "e"),
    ]
    assert profile.rig_config == tmp_path / "rig_config.json"


def test_behavior_rejects_more_than_one_root(make_context, tmp_path):
    context = make_context("behavior", [tmp_path / "a", tmp_path / "b"])

    with pytest.raises(ValueError, match="exactly one root"):
        context.builder_profile()


def test_ecephys_requires_rig_config(make_context, tmp_path):
    context = make_context("ecephys")
    instrument = tmp_path / "instrument.json"
    bare = write_machine_config(tmp_path / "bare.toml", roots=[tmp_path / "d"], instrument_json=instrument)
    machine = load_machine_config(bare)

    with pytest.raises(ValueError, match="needs rig_config"):
        RigContext(rig=context.rig, machine=machine).builder_profile()


def test_packaged_profile_may_not_set_machine_fields(make_context):
    context = make_context("behavior", profile_extra='instrument_id = "TYPED_BY_HAND"\n')

    with pytest.raises(ValueError, match="belong in the machine config"):
        context.builder_profile()


def test_profile_modality_must_match_the_rig(make_context):
    context = make_context("behavior")
    ecephys_rig = type(context.rig)("test-rig", "ecephys", context.rig.builder_profile)

    with pytest.raises(ValueError, match="is 'behavior', but rig 'test-rig' is 'ecephys'"):
        RigContext(rig=ecephys_rig, machine=context.machine).builder_profile()


@pytest.mark.parametrize(
    ("rig_name", "example"),
    [("rig323-ephys", "rig323-ephys.rig.toml"), ("rig323-behavior", "rig323-behavior.rig.toml")],
)
def test_packaged_rig323_profiles_assemble_with_the_example_machine_configs(tmp_path, rig_name, example):
    instrument = tmp_path / "instrument.json"
    instrument.write_text(json.dumps({"instrument_id": INSTRUMENT_ID}))
    text = (Path(__file__).parents[1] / "examples" / example).read_text()
    config = tmp_path / "rig.toml"
    config.write_text(text.replace("C:/metadata/instrument.json", instrument.as_posix()))

    profile = RigContext(rig=get_rig(rig_name), machine=load_machine_config(config)).builder_profile()

    assert profile.instrument_id == INSTRUMENT_ID
    assert profile.modality == get_rig(rig_name).modality
