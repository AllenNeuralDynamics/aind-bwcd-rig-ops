"""Example test module."""

import aind_bwcd_rig_ops


def test_version():
    """Test that version is defined."""
    assert aind_bwcd_rig_ops.__version__ is not None
    assert isinstance(aind_bwcd_rig_ops.__version__, str)
