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

## Setting up a rig PC

Open PowerShell on the rig PC and run:

```powershell
irm https://raw.githubusercontent.com/AllenNeuralDynamics/aind-bwcd-rig-ops/main/scripts/deploy.ps1 | iex
```

This runs [`scripts/deploy.ps1`](scripts/deploy.ps1), which:

1. installs [uv](https://docs.astral.sh/uv/) if it is missing;
2. installs or upgrades the `rig-ops` command for the current user;
3. on first setup, runs `rig-ops init` to write this rig's machine config to
   `C:\ProgramData\AIND\rig-ops\rig.toml` and opens it in Notepad, so you can
   correct the recording folders;
4. runs `rig-ops preflight`, which checks the config, the recording folders and
   the stage share, one `OK` or `FAIL` line each.

Run the same line again to upgrade; it keeps the existing config. Open a new
PowerShell window afterwards so `rig-ops` is on the PATH.

`init` identifies the rig from the MPE computer registry. If it cannot, or to
install a particular release, pass the rig name or version:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/AllenNeuralDynamics/aind-bwcd-rig-ops/main/scripts/deploy.ps1))) -Rig rig323-ephys -Version 0.2.0
```

The machine config, `rig.toml`, lists the folders this PC's recordings are
written under. The package holds only what every machine running the rig
shares (stage share, timezone, matching window), so changing a drive letter
needs no release: edit the file and rerun `rig-ops preflight` until every line
reads `OK`. To keep the file elsewhere, set `AIND_RIG_OPS_CONFIG` to its path,
or pass `--config` to any command.

By hand, the install is `uv tool install --python 3.13 --upgrade aind-bwcd-rig-ops`
followed by `rig-ops init`. Python 3.13, because aind-data-schema caps pydantic
below the first release with Python 3.14 wheels.

## CLI

Check the machine config, the recording folders, and that the stage share is reachable:

```powershell
rig-ops preflight
```

List recordings, newest first and numbered from 1:

```powershell
rig-ops recordings
```

Copy a recording into its session folder on the stage share. `--recording` takes `latest` (the
default), a number from `recordings`, a folder name, or a path:

```powershell
rig-ops push --subject 786867 --dry-run
rig-ops push --subject 786867 --recording 2
rig-ops push --subject 786867 --recording 786867_2026-12-03_10-12-00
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

```powershell
rig-ops status --subject 786867
```

This package stops once the files are in the session folder. Upload is the
transfer service's job, from the stage share.

## Development

Run `uv sync`, then prefix commands with `uv run` (`uv run rig-ops preflight --rig rig323-ephys`). To work
on `aind-acquisition-builder` at the same time, install a checkout of it over the released one with
`uv pip install -e ../aind-acquisition-builder`.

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
