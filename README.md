# AIND BWCD rig ops

![CI](https://github.com/AllenNeuralDynamics/aind-bwcd-rig-ops/actions/workflows/ci-call.yml/badge.svg)
[![PyPI - Version](https://img.shields.io/pypi/v/aind-bwcd-rig-ops)](https://pypi.org/project/aind-bwcd-rig-ops/)
[![semantic-release: angular](https://img.shields.io/badge/semantic--release-angular-e10079?logo=semantic-release)](https://github.com/semantic-release/semantic-release)
[![License](https://img.shields.io/badge/license-MIT-brightgreen)](LICENSE)
[![ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Copier](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border.json)](https://github.com/copier-org/copier)

`aind-bwcd-rig-ops` moves recordings off BWCD rigs. Each rig copies its
recording into a session folder on the stage share that both rigs agree on, in
the layout the transfer service uploads. It generates no metadata and assumes
none exists. `aind-acquisition-builder` does the session matching, layout and
robocopy; this package knows which rig it is on and where its recordings are.

The CLI rig names, such as `rig323-ephys`, are local operator aliases.

Each rig is pinned to a logical computer id, such as `ND_Ephys.2-Ephys`, and
the commands below detect the rig by asking the MPE computer registry at
`http://mpe-computers/v2.0` which machine they are running on. Hostnames are
therefore never stored here, and a machine swap needs no change to this
package. Pass `--rig` to override detection, and off a rig it is required: an
unrecognized machine raises rather than guessing a profile, since driving the
ephys box with the behavior profile would stage the wrong modality.

## Installation

On a rig PC, with [uv](https://docs.astral.sh/uv/) installed, run
[`scripts/deploy.ps1`](scripts/deploy.ps1). It installs or upgrades the
`rig-ops` command for the current user, then runs `rig-ops preflight`; pass
`-Version 0.2.0` to install a particular release. By hand:

```powershell
uv tool install --python 3.13 --upgrade aind-bwcd-rig-ops
```

Python 3.13, because aind-data-schema caps pydantic below the first release
with Python 3.14 wheels.

To develop the code, run `uv sync`. To work on `aind-acquisition-builder` at
the same time, install a checkout of it over the released one with
`uv pip install -e ../aind-acquisition-builder`.

## Setting up a rig PC

Each rig PC needs one machine config file, `rig.toml`, listing the folders its
recordings are written under. The package holds only what every machine
running the rig shares (stage share, timezone, matching window), so changing a
drive letter needs no release.

1. Copy the example for the rig from `examples/` to
   `C:\ProgramData\AIND\rig-ops\rig.toml` and correct its paths.
2. Run `rig-ops preflight` until every line reads `OK`.

To keep the file elsewhere, set `AIND_RIG_OPS_CONFIG` to its path, or pass
`--config` to any command.

## CLI

Check the machine config, the recording folders, and that the stage share is reachable:

```bash
uv run rig-ops preflight
```

List recordings, newest first and numbered from 1:

```bash
uv run rig-ops recordings
```

Copy a recording into its session folder on the stage share. `--recording` takes `latest` (the
default), a number from `recordings`, a folder name, or a path:

```bash
uv run rig-ops push --subject 786867 --dry-run
uv run rig-ops push --subject 786867 --recording 2
uv run rig-ops push --subject 786867 --recording 786867_2026-12-03_10-12-00
```

Any core metadata file already in the recording folder's `metadata-dir/` or
top level (`subject.json`, `session.json`, `acquisition.json`, ...; v1 or v2)
is carried to the session folder's `metadata-dir/`, which is what the upload
job's `metadata_dir` should point at. A file is never written over a different one already
there, and v1 and v2 files are never mixed in one session; `push` lists any it
refused and exits 1, after copying the data.

A number or `latest` names a place in the list, which moves when a new
recording lands, so `push` shows the folder it resolved to and asks before
copying. `--yes` skips the question; naming the folder or using `--dry-run`
never asks. Without a terminal to ask on, `push` refuses rather than guess.

See which rigs have pushed into the session a recording joins, and which
metadata files are already there, each with its schema generation:

```bash
uv run rig-ops status --subject 786867
```

This package stops once the files are in the session folder. Upload is the
transfer service's job, from the stage share.

## Development

Please test your changes using the full linting and testing suite:

```bash
./scripts/run_linters_and_checks.sh -c
```

Or run individual commands:
```bash
uv run --frozen ruff format          # Code formatting
uv run --frozen ruff check           # Linting
uv run --frozen mypy                 # Type checking
uv run --frozen interrogate -v src   # Documentation coverage
uv run --frozen codespell --check-filenames  # Spell checking
uv run --frozen pytest --cov aind_bwcd_rig_ops # Tests with coverage
```



## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
