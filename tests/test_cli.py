"""Tests for the operator CLI."""

import os
from pathlib import Path
from typing import Any

import pytest
from aind_acquisition_builder.metadata import MetadataPlan

from aind_bwcd_rig_ops import cli


def _touch_dir(path: Path, mtime: float) -> None:
    path.mkdir(parents=True)
    os.utime(path, (mtime, mtime))


@pytest.fixture
def two_recordings(make_context, tmp_path, monkeypatch):
    """A behavior rig with an older and a newer recording, wired into the CLI."""
    root = tmp_path / "recordings"
    _touch_dir(root / "786867_2026-07-08_09-00-00", 10)
    _touch_dir(root / "786867_2026-07-08_10-12-00", 20)
    context = make_context("behavior", [root])
    monkeypatch.setattr(cli, "load_context", lambda rig, config: context)
    return context


@pytest.fixture
def pushed(monkeypatch) -> list[str]:
    """Record the recording each push receives instead of copying anything."""
    names: list[str] = []

    class Result:
        session_dir = Path("session")
        plan_text = "plan"
        metadata = MetadataPlan()

    def fake_push(context: Any, candidate: Any, **kwargs: Any) -> Result:
        names.append(candidate.name)
        return Result()

    monkeypatch.setattr(cli, "push_rig_recording", fake_push)
    return names


def _answer(monkeypatch, reply: str | None) -> None:
    """Answer the confirmation prompt, or make it fail the test when *reply* is None."""
    monkeypatch.setattr(cli, "_interactive", lambda: True)

    def respond(prompt: str) -> str:
        if reply is None:
            raise AssertionError("push asked for confirmation it should not need")
        return reply

    monkeypatch.setattr("builtins.input", respond)


def test_cli_help_runs(capsys):
    with pytest.raises(SystemExit) as exc_info:
        cli.main(["--help"])

    assert exc_info.value.code == 0
    assert "push" in capsys.readouterr().out


def test_cli_rigs_lists_the_computer_id_of_each_rig(capsys):
    assert cli.Rigs().run() == 0

    out = capsys.readouterr().out
    assert "rig323-ephys\tecephys\tND_Ephys.2-Ephys\t" in out
    assert "rig323-behavior\tbehavior\tND_Ephys.2-Beh\t" in out


def test_recordings_are_numbered_from_one_newest_first(two_recordings, capsys):
    assert cli.Recordings().run() == 0

    lines = capsys.readouterr().out.splitlines()
    assert [line.split("\t")[0].strip() for line in lines] == ["1", "2"]
    assert "786867_2026-07-08_10-12-00" in lines[0]
    assert "786867_2026-07-08_09-00-00" in lines[1]


def test_commands_pass_rig_and_config_through_unresolved(monkeypatch, make_context, tmp_path):
    seen: list[tuple[str | None, Path | None]] = []
    context = make_context("behavior")

    def fake_load(rig: str | None, config: Path | None) -> Any:
        seen.append((rig, config))
        return context

    monkeypatch.setattr(cli, "load_context", fake_load)

    cli.Recordings().run()
    cli.Recordings(rig="rig323-behavior", config=tmp_path / "rig.toml").run()

    assert seen == [(None, None), ("rig323-behavior", tmp_path / "rig.toml")]


def test_push_by_number_pushes_what_was_confirmed(two_recordings, pushed, monkeypatch, capsys):
    _answer(monkeypatch, "y")

    assert cli.Push(subject="786867", recording="2").run() == 0

    assert pushed == ["786867_2026-07-08_09-00-00"]
    assert "Recording: 786867_2026-07-08_09-00-00" in capsys.readouterr().out


@pytest.mark.parametrize("reply", ["n", "", "maybe"])
def test_push_latest_without_a_yes_pushes_nothing(two_recordings, pushed, monkeypatch, reply):
    _answer(monkeypatch, reply)

    assert cli.Push(subject="786867").run() == 1
    assert pushed == []


def test_push_latest_without_a_terminal_refuses(two_recordings, pushed, monkeypatch, capsys):
    monkeypatch.setattr(cli, "_interactive", lambda: False)

    assert cli.Push(subject="786867").run() == 1

    assert pushed == []
    assert "--yes" in capsys.readouterr().err


@pytest.mark.parametrize(
    "options",
    [
        {"yes": True},
        {"dry_run": True},
        {"recording": "786867_2026-07-08_09-00-00"},
    ],
)
def test_push_skips_confirmation_when_it_adds_nothing(two_recordings, pushed, monkeypatch, options):
    _answer(monkeypatch, None)

    assert cli.Push(subject="786867", **options).run() == 0
    assert len(pushed) == 1


def test_main_reports_a_missing_machine_config_without_a_traceback(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc_info:
        cli.main(["recordings", "--rig", "rig323-ephys", "--config", str(tmp_path / "absent.toml")])

    assert exc_info.value.code == 2
    assert capsys.readouterr().err.startswith("error: no machine config at")


def test_status_shows_what_has_landed_and_what_it_waits_for(monkeypatch, make_context, tmp_path, capsys):
    (tmp_path / "recordings" / "786867_2026-07-08_10-12-00").mkdir(parents=True)
    context = make_context("ecephys", stage=tmp_path / "stage")
    session_dir = tmp_path / "stage" / "ecephys_786867_2026-07-08_10-12-00"
    (session_dir / "behavior").mkdir(parents=True)
    monkeypatch.setattr(cli, "load_context", lambda rig, config: context)

    assert cli.Status(subject="786867").run() == 0

    out = capsys.readouterr().out
    assert "Landed: behavior" in out
    assert "Waiting for: ecephys" in out
    assert "Metadata files: none" in out


def test_status_names_each_metadata_file_with_its_schema_generation(monkeypatch, make_context, tmp_path, capsys):
    (tmp_path / "recordings" / "786867_2026-07-08_10-12-00").mkdir(parents=True)
    context = make_context("ecephys", stage=tmp_path / "stage")
    session_dir = tmp_path / "stage" / "ecephys_786867_2026-07-08_10-12-00"
    (session_dir / "metadata-dir").mkdir(parents=True)
    (session_dir / "metadata-dir" / "session.json").write_text('{"schema_version": "1.0.4"}')
    monkeypatch.setattr(cli, "load_context", lambda rig, config: context)

    cli.Status(subject="786867").run()

    assert "Metadata files: session.json (v1)" in capsys.readouterr().out


def test_push_exits_nonzero_when_metadata_was_refused(two_recordings, monkeypatch, capsys):
    class Result:
        session_dir = Path("session")
        plan_text = "metadata NOT carried: subject.json differs"
        metadata = MetadataPlan(conflicts=("subject.json differs",))

    monkeypatch.setattr(cli, "push_rig_recording", lambda context, candidate, **kwargs: Result())

    assert cli.Push(subject="786867", yes=True).run() == 1
    assert "not carried" in capsys.readouterr().err


def test_init_writes_the_rig_example_and_refuses_to_overwrite(tmp_path, capsys):
    config = tmp_path / "AIND" / "rig-ops" / "rig.toml"

    cli.main(["init", "--rig", "rig323-ephys", "--config", str(config)])

    template = cli.resolve_rig("rig323-ephys").machine_config_template
    assert template is not None
    assert config.read_text() == template.read_text()
    assert "rig-ops preflight" in capsys.readouterr().out

    config.write_text("edited")
    with pytest.raises(SystemExit) as exc_info:
        cli.main(["init", "--rig", "rig323-ephys", "--config", str(config)])
    assert exc_info.value.code == 2
    assert "already exists" in capsys.readouterr().err
    assert config.read_text() == "edited"
