"""Tests for the operator CLI."""

import pytest

from aind_bwcd_rig_ops import cli
from aind_bwcd_rig_ops.rigs import RigDefinition


def test_cli_help_runs(capsys):
    with pytest.raises(SystemExit) as exc_info:
        cli.main(["--help"])

    assert exc_info.value.code == 0
    assert "push" in capsys.readouterr().out


def test_cli_recordings_works_with_temporary_rig(monkeypatch, tmp_path, capsys):
    root = tmp_path / "recordings"
    recording = root / "786867_2026-07-08_10-12-00"
    recording.mkdir(parents=True)
    rig = RigDefinition("test-rig", "behavior", tmp_path / "profile.toml", (root,))

    monkeypatch.setattr(cli, "get_rig", lambda name: rig)

    code = cli.Recordings("test-rig").run()

    assert code == 0
    assert "786867_2026-07-08_10-12-00" in capsys.readouterr().out
