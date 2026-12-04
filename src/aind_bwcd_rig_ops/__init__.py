"""Operator commands for moving data off BWCD rigs."""

from importlib.metadata import PackageNotFoundError, version

from aind_bwcd_rig_ops.rigs import RigDefinition, get_rig, list_rigs

try:
    __version__ = version("aind-bwcd-rig-ops")
except PackageNotFoundError:
    __version__ = "0.0.0.dev0"

__all__ = ["RigDefinition", "__version__", "get_rig", "list_rigs"]
