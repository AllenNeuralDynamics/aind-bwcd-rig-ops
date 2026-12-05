"""Local rig preflight checks."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from aind_bwcd_rig_ops.context import RigContext
from aind_bwcd_rig_ops.discovery import list_recordings
from aind_bwcd_rig_ops.machine import load_machine_config, read_instrument_id
from aind_bwcd_rig_ops.rigs import RigDefinition


@dataclass(frozen=True)
class CheckResult:
    """Result for one preflight check."""

    name: str
    ok: bool
    message: str


def run_preflight(rig: RigDefinition, config: Path) -> tuple[CheckResult, ...]:
    """Check everything a push from this machine depends on, reporting each failure instead of stopping at the first."""
    results: list[CheckResult] = [
        CheckResult("rig", True, f"{rig.name} ({rig.modality}, computer {rig.computer_id or 'unregistered'})"),
        _path_check("builder profile", rig.builder_profile, expected_kind="file"),
    ]

    try:
        machine = load_machine_config(config)
    except (FileNotFoundError, ValueError) as exc:
        results.append(CheckResult("machine config", False, str(exc)))
        return tuple(results)
    results.append(CheckResult("machine config", True, f"loaded: {config}"))

    for root in machine.recording_roots:
        results.append(_path_check(f"recording root {root.name}", root.path, expected_kind="directory"))

    try:
        instrument_id = read_instrument_id(machine.instrument_json)
    except ValueError as exc:
        results.append(CheckResult("instrument", False, str(exc)))
    else:
        results.append(CheckResult("instrument", True, f"{instrument_id} from {machine.instrument_json}"))

    if machine.rig_config is not None:
        results.append(_path_check("rig config", machine.rig_config, expected_kind="file"))
    if machine.insertions_dir is not None:
        results.append(_path_check("insertions", machine.insertions_dir, expected_kind="directory"))

    context = RigContext(rig=rig, machine=machine)
    try:
        context.builder_profile()
    except (OSError, ValueError) as exc:
        results.append(CheckResult("builder profile assembly", False, str(exc)))
    else:
        results.append(CheckResult("builder profile assembly", True, "packaged settings and machine paths combine"))

    recordings = list_recordings(context)
    message = f"found {len(recordings)} recording(s)" if recordings else "WARNING: no recordings found"
    results.append(CheckResult("recordings", True, message))
    return tuple(results)


def _path_check(name: str, path: Path, *, expected_kind: str | None = None) -> CheckResult:
    if not path.exists():
        return CheckResult(name, False, f"missing: {path}")

    if expected_kind == "file" and not path.is_file():
        return CheckResult(name, False, f"not a file: {path}")

    if expected_kind == "directory" and not path.is_dir():
        return CheckResult(name, False, f"not a directory: {path}")

    return CheckResult(name, True, f"found: {path}")
