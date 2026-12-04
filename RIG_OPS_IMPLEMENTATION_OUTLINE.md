# BWCD rig-ops implementation outline

This is a handoff outline for a new implementation conversation started in:

```bash
cd ~/Documents/Code/make-mri-metadata/aind-bwcd-rig-ops
```

The goal is to implement the rig-operations layer above
`../aind-acquisition-builder`. Keep it thin: the rig-ops package should know
local rig facts and operator workflow, while `aind-acquisition-builder` owns
shared acquisition-asset construction.

## Ground Rules

- Do not use graphify.
- Use `uv` for Python commands and environment management.
- Python minimum can be `>=3.12`.
- Prefer `tyro` for CLI.
- Keep the first pass easy to review. Do not build a generic workflow engine,
  plugin system, or large configuration DSL.
- Do not duplicate `aind-acquisition-builder` internals.

## Context To Inspect First

In `aind-bwcd-rig-ops`, inspect:

- `AGENTS.md`
- `CLAUDE.md`, if present
- `README.md`
- `pyproject.toml`
- source tree
- tests

In sibling `../aind-acquisition-builder`, inspect:

- `README.md`
- `RIG_LAYERING.md`
- `src/aind_acquisition_builder/profiles.py`
- `src/aind_acquisition_builder/push.py`
- `src/aind_acquisition_builder/scripts/cli.py`

`aind-acquisition-builder` should already own:

- session rendezvous;
- transfer plans;
- robocopy execution;
- behavior/ecephys staged layout rules;
- partial metadata writes;
- acquisition merge;
- CLI/API access through `aind_acquisition_builder.push.push_recording`,
  `aind_acquisition_builder.profiles.load_profile`, and merge helpers.

## Target Shape

```text
aind-bwcd-rig-ops/
  pyproject.toml
  README.md
  profiles/
    rig323_ephys.toml
    rig323_behavior.toml
  src/aind_bwcd_rig_ops/
    __init__.py
    cli.py          # tyro CLI
    rigs.py         # rig registry and RigDefinition
    discovery.py    # latest/list recording discovery
    preflight.py    # local path/config checks
    builder.py      # narrow wrapper around aind-acquisition-builder
    finalize.py     # status + merge orchestration
    state.py        # optional small run/status records
    upload.py       # optional stub for future upload integration
  tests/
    test_rigs.py
    test_discovery.py
    test_preflight.py
    test_builder.py
    test_cli.py
```

## Operator CLI

Implement a `tyro` CLI with commands like:

```bash
rig-ops preflight --rig rig323-ephys
rig-ops recordings --rig rig323-ephys
rig-ops push --rig rig323-ephys --subject 786867 --recording latest
rig-ops push --rig rig323-behavior --subject 786867 --recording latest
rig-ops status --rig rig323-ephys --subject 786867 --recording latest
rig-ops finalize --rig rig323-ephys --subject 786867 --recording latest
```

The CLI should be operator-facing and rig-specific. Internally, it should still
translate to calls into `aind-acquisition-builder`.

## Project Metadata

Update `pyproject.toml` to include:

- `requires-python = ">=3.12"`
- dependency on `tyro`
- dependency on `aind-acquisition-builder`
- local editable/path source for `../aind-acquisition-builder` if this repo
  uses `uv`
- console script:

```toml
[project.scripts]
rig-ops = "aind_bwcd_rig_ops.cli:main"
```

If optional upload dependencies are needed later, add an `upload` extra. Do not
make upload part of the first-pass core unless the repo already has a clear
upload integration target.

## Rig Registry

Create a small explicit registry before adding dynamic configuration.

Suggested model:

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True)
class RigDefinition:
    name: str
    modality: Literal["ecephys", "behavior"]
    builder_profile: Path
    recording_roots: tuple[Path, ...]
    expected_paths: tuple[Path, ...] = ()
    recording_globs: tuple[str, ...] = ("*",)
```

Expose:

```python
def get_rig(name: str) -> RigDefinition: ...
def list_rigs() -> tuple[RigDefinition, ...]: ...
```

Keep real rig path values easy to edit. If production paths are not known, use
obvious placeholders in packaged profiles and tests with temporary paths.

Do not make each recording have its own upload script. The recording should be
an argument to a stable rig command.

## Recording Discovery

Support three selectors:

- explicit existing path;
- explicit folder name under a configured recording root;
- `latest`, resolved by modified time across configured roots.

Suggested API:

```python
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class RecordingCandidate:
    name: str
    path: Path
    modified_at: datetime


def list_recordings(rig: RigDefinition) -> list[RecordingCandidate]: ...
def resolve_recording(rig: RigDefinition, selector: str) -> RecordingCandidate: ...
```

For `latest`, choose the newest candidate. For explicit selectors, accept either
an existing path or a folder name under one of the rig's `recording_roots`.

Keep this module about discovery only. It should not know how to copy, rename,
merge, or upload data.

## Preflight

Implement boring local checks:

- builder profile exists;
- recording roots exist;
- expected paths exist;
- optional warning if no recordings are found.

Suggested API:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    message: str


def run_preflight(rig: RigDefinition) -> tuple[CheckResult, ...]: ...
```

The CLI should exit nonzero on failed checks unless `--warn-only` is passed.
Keep output plain and actionable.

## Builder Wrapper

Add a narrow wrapper around `aind-acquisition-builder` rather than shelling out
by default.

Suggested API:

```python
from datetime import datetime

from aind_acquisition_builder.profiles import load_profile
from aind_acquisition_builder.push import PushResult, push_recording


def push_rig_recording(
    rig: RigDefinition,
    *,
    subject_id: str,
    recording: str,
    dry_run: bool = False,
    start_time: datetime | None = None,
    window_hours: float = 2.0,
) -> PushResult:
    profile = load_profile(rig.builder_profile)
    candidate = resolve_recording(rig, recording)
    return push_recording(
        profile,
        subject_id=subject_id,
        recording=candidate.name,
        start_time=start_time,
        window_hours=window_hours,
        dry_run=dry_run,
    )
```

Be careful about the builder contract: if `aind-acquisition-builder` expects
`recording` to be relative to the profile source roots, preserve that contract.
Do not duplicate transfer planning or staged layout logic here.

## Status And Finalize

Implement `status` as a read-only summary:

- resolved rig;
- resolved recording;
- expected session directory if inferable;
- present `partial_*.json` files;
- whether `acquisition.json` exists;
- missing expected partials if the rig family expects both behavior and ecephys.

Implement `finalize` as orchestration around builder merge helpers or the
builder CLI equivalent. It should not implement merge semantics itself.

Suggested status model:

```python
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SessionStatus:
    session_dir: Path | None
    partials: tuple[Path, ...]
    acquisition_json: Path | None
    missing_modalities: tuple[str, ...]
```

If the session directory cannot be inferred without running rendezvous, report
that clearly. Avoid creating directories from `status`.

## Upload

Keep upload out of the first pass unless the existing repo already has a clear
upload target.

If adding a placeholder, make it explicit:

```python
def submit_upload(...):
    raise NotImplementedError("Upload submission is not implemented yet.")
```

Upload policy belongs above asset construction. Copying, layout, partials, and
merge stay in `aind-acquisition-builder`.

## CLI Implementation Notes

Use dataclass subcommands with `tyro`.

Suggested command dataclasses:

```python
@dataclass(frozen=True)
class Preflight:
    rig: str
    warn_only: bool = False


@dataclass(frozen=True)
class Recordings:
    rig: str
    limit: int = 10


@dataclass(frozen=True)
class Push:
    rig: str
    subject: str
    recording: str = "latest"
    dry_run: bool = False
    window_hours: float = 2.0


@dataclass(frozen=True)
class Status:
    rig: str
    subject: str
    recording: str = "latest"


@dataclass(frozen=True)
class Finalize:
    rig: str
    subject: str
    recording: str = "latest"
    acquisition_type: str = "Ephys + Behavior"
```

Keep printed output concise:

- `preflight`: one line per check;
- `recordings`: newest first with modified time and path;
- `push`: session directory, planned or completed copy steps, partial written;
- `status`: session directory, partials, acquisition JSON state;
- `finalize`: merged output path.

## Tests

Use `tmp_path` and monkeypatches. Tests should not require real rig drives, SMB,
robocopy, upload credentials, or real metadata packages.

Minimum tests:

- registry lists known rigs;
- unknown rig raises a clear error;
- discovery lists candidates sorted newest first;
- discovery resolves `latest`;
- discovery resolves explicit folder name;
- discovery resolves explicit path;
- preflight reports missing builder profile;
- preflight reports missing recording roots;
- builder wrapper passes expected arguments to mocked `push_recording`;
- CLI help runs;
- CLI `recordings` works against a temporary registry if injection is easy.

For builder integration tests, mock:

```python
aind_bwcd_rig_ops.builder.load_profile
aind_bwcd_rig_ops.builder.push_recording
```

Do not run robocopy in rig-ops tests. That belongs in builder-level tests.

## README Updates

Add:

- one-paragraph purpose;
- architecture boundary: this package is rig-local orchestration above
  `aind-acquisition-builder`;
- install/dev commands with `uv`;
- example commands for `preflight`, `recordings`, `push`, `status`, and
  `finalize`;
- note that upload integration is separate/future unless implemented.

Example wording:

```markdown
`aind-bwcd-rig-ops` provides operator-facing commands for BWCD rigs. It knows
which rig profile and local recording roots to use, then delegates session
rendezvous, transfer layout, robocopy, partial metadata writes, and merge to
`aind-acquisition-builder`.
```

## Verification

Use the repo's existing checks if present. If there is no established check
script, run at least:

```bash
uv run ruff format
uv run ruff check
uv run mypy
uv run pytest
```

If this repo uses `rtk`, prefix commands as required by the local instructions.

## Review Boundary

Use this boundary when deciding where logic belongs:

- canonical staged asset layout belongs in `aind-acquisition-builder`;
- robocopy behavior belongs in `aind-acquisition-builder`;
- rendezvous belongs in `aind-acquisition-builder`;
- partial JSON and acquisition merge semantics belong in
  `aind-acquisition-builder`;
- local rig paths, operator commands, preflight checks, recording discovery, and
  upload submission policy belong in rig-ops;
- modality-specific stream generation belongs in the relevant metadata package
  and should be imported lazily by the builder layer.

The first implementation is successful when an operator can run one stable
command per rig and recording, while the package remains small enough to review
module by module.
