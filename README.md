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
schema `instrument_id` lives in the builder profile and should match
`Instrument.instrument_id` from `aind-data-schema`.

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

The packaged Rig 323 profiles currently contain obvious placeholder paths and
an obvious placeholder `instrument_id`. Replace them before running production
pushes.

## CLI

Run a local preflight:

```bash
uv run rig-ops preflight
```

List recent recordings:

```bash
uv run rig-ops recordings
```

Push a recording through `aind-acquisition-builder`:

```bash
uv run rig-ops push --subject 786867 --recording latest --dry-run
uv run rig-ops push --rig rig323-behavior --subject 786867 --recording latest
```

Inspect staged partial metadata and merge whatever partials are present:

```bash
uv run rig-ops status --subject 786867 --recording latest
uv run rig-ops finalize --subject 786867 --recording latest
```

Upload submission is not implemented in this package yet. Upload policy belongs
above asset construction; copy, layout, partial metadata, and merge remain in
`aind-acquisition-builder`.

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
