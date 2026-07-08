"""operations for moving data off of bwcd rigs"""

from importlib.metadata import PackageNotFoundError, version

try:
    __version__ = version("aind-bwcd-rig-ops")
except PackageNotFoundError:
    __version__ = "0.0.0.dev0"
