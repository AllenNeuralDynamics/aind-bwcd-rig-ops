# AIND BWCD rig ops

![CI](https://github.com/AllenNeuralDynamics/aind-bwcd-rig-ops/actions/workflows/ci-call.yml/badge.svg)
[![PyPI - Version](https://img.shields.io/pypi/v/aind-bwcd-rig-ops)](https://pypi.org/project/aind-bwcd-rig-ops/)
[![semantic-release: angular](https://img.shields.io/badge/semantic--release-angular-e10079?logo=semantic-release)](https://github.com/semantic-release/semantic-release)
[![License](https://img.shields.io/badge/license-MIT-brightgreen)](LICENSE)
[![ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Copier](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/copier-org/copier/master/img/badge/badge-grayscale-inverted-border.json)](https://github.com/copier-org/copier)

`aind-bwcd-rig-ops` provides operator-facing commands for BWCD rigs. It knows
which rig profile and local recording roots to use, then delegates session
rendezvous, transfer layout, robocopy, partial metadata writes, and acquisition
merge to `aind-acquisition-builder`.

The CLI rig names, such as `rig323-ephys`, are local operator aliases. The
schema `instrument_id` is read from the rig's own `instrument.json`, so it
always names a registered instrument version.

Each rig is pinned to a logical computer id, such as `ND_Ephys.2-Ephys`, and
the commands below detect the rig by asking the MPE computer registry at
`http://mpe-computers/v2.0` which machine they are running on. Hostnames are
therefore never stored here, and a machine swap needs no change to this
package. Pass `--rig` to override detection, and off a rig it is required: an
unrecognized machine raises rather than guessing a profile, since driving the
ephys box with the behavior profile would stage the wrong modality.

## Installation

To develop the code, run:

```bash
uv sync
```

## Setting up a rig PC

Each rig PC needs one machine config file, `rig.toml`, holding the paths that
belong to that machine: its recording drives, its `instrument.json`, and for
ephys its `rig_config.json` and insertions folder. The package holds only what
every machine running the rig shares (stage share, timezone, rendezvous
window), so changing a drive letter or swapping the instrument file needs no
release.

1. Copy the example for the rig from `examples/` to
   `C:\ProgramData\AIND\rig-ops\rig.toml` and correct its paths.
2. Put the rig's current `instrument.json` where `instrument_json` points. The
   acquisition takes its `instrument_id` from this file, so replace it whenever
   a new instrument version is registered.
3. Run `rig-ops preflight` until every line reads `OK`.

To keep the file elsewhere, set `AIND_RIG_OPS_CONFIG` to its path, or pass
`--config` to any command.

## CLI

Check the machine config and every path a push depends on:

```bash
uv run rig-ops preflight
```

List recordings, newest first and numbered from 1:

```bash
uv run rig-ops recordings
```

Push a recording into its staged session. `--recording` takes `latest` (the
default), a number from `recordings`, a folder name, or a path:

```bash
uv run rig-ops push --subject 786867 --dry-run
uv run rig-ops push --subject 786867 --recording 2
uv run rig-ops push --subject 786867 --recording 786867_2026-12-03_10-12-00
```

A number or `latest` names a place in the list, which moves when a new
recording lands, so `push` shows the folder it resolved to and asks before
copying. `--yes` skips the question; naming the folder or using `--dry-run`
never asks. Without a terminal to ask on, `push` refuses rather than guess.

Inspect staged partial metadata and merge whatever partials are present:

```bash
uv run rig-ops status --subject 786867
uv run rig-ops finalize --subject 786867
```

This package stops at the staged session and its `acquisition.json`. Upload is
the transfer service's job, from the stage share.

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
