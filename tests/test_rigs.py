"""Tests for rig registry behavior."""

import pytest

from aind_bwcd_rig_ops.rigs import get_rig, list_rigs


def test_registry_lists_known_rigs():
    names = {rig.name for rig in list_rigs()}

    assert "rig323-ephys" in names
    assert "rig323-behavior" in names


def test_unknown_rig_raises_clear_error():
    with pytest.raises(ValueError, match="unknown rig"):
        get_rig("missing-rig")
