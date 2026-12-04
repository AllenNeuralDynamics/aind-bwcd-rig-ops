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

    monkeypatch.setattr(cli, "resolve_rig", lambda name: rig)

    code = cli.Recordings(rig="test-rig").run()

    assert code == 0
    assert "786867_2026-07-08_10-12-00" in capsys.readouterr().out


def test_cli_detects_the_rig_when_none_is_named(monkeypatch, tmp_path, capsys):
    root = tmp_path / "recordings"
    (root / "786867_2026-07-08_10-12-00").mkdir(parents=True)
    rig = RigDefinition("test-rig", "behavior", tmp_path / "profile.toml", (root,))
    seen: list[str | None] = []

    def fake_resolve(name: str | None = None) -> RigDefinition:
        seen.append(name)
        return rig

    monkeypatch.setattr(cli, "resolve_rig", fake_resolve)

    assert cli.Recordings().run() == 0
    assert seen == [None]
    assert "786867_2026-07-08_10-12-00" in capsys.readouterr().out


def test_cli_rigs_lists_the_computer_id_of_each_rig(capsys):
    assert cli.Rigs().run() == 0

    out = capsys.readouterr().out
    assert "rig323-ephys\tecephys\tND_Ephys.2-Ephys\t" in out
    assert "rig323-behavior\tbehavior\tND_Ephys.2-Beh\t" in out
