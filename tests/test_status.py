"""Tests for the read-only session status."""

from aind_bwcd_rig_ops.discovery import resolve_recording
from aind_bwcd_rig_ops.status import get_session_status

RECORDING = "786867_2026-07-08_10-12-00"
SESSION = "ecephys_786867_2026-07-08_10-12-00"


def _context(make_context, tmp_path):
    (tmp_path / "source" / RECORDING).mkdir(parents=True)
    context = make_context("ecephys", [tmp_path / "source"], stage=tmp_path / "stage")
    return context, resolve_recording(context, "latest")


def test_status_lists_landed_modalities_and_whatever_metadata_is_there(make_context, tmp_path):
    context, candidate = _context(make_context, tmp_path)
    session_dir = tmp_path / "stage" / SESSION
    (session_dir / "ecephys").mkdir(parents=True)
    (session_dir / "metadata-dir").mkdir()
    (session_dir / "metadata-dir" / "subject.json").write_text('{"schema_version": "2.0.0"}')
    (session_dir / "partial_ecephys.json").write_text("{}")

    status = get_session_status(context, candidate, subject_id="786867")

    assert status.session_dir == session_dir
    assert status.modalities == ("ecephys",)
    assert status.missing_modalities == ("behavior",)
    assert [(item.name, item.generation) for item in status.metadata_files] == [("subject.json", "v2")]


def test_status_before_any_push_names_the_session_it_would_create(make_context, tmp_path):
    context, candidate = _context(make_context, tmp_path)

    status = get_session_status(context, candidate, subject_id="786867")

    assert status.session_dir == tmp_path / "stage" / SESSION
    assert status.modalities == ()
    assert status.missing_modalities == ("ecephys", "behavior")
    assert status.message == "no rig has pushed this session yet"


def test_status_reports_an_unparsable_recording_name(make_context, tmp_path):
    (tmp_path / "source" / "not-a-session-name").mkdir(parents=True)
    context = make_context("ecephys", [tmp_path / "source"])

    status = get_session_status(context, resolve_recording(context, "latest"), subject_id="786867")

    assert status.session_dir is None
    assert status.message is not None


def test_status_finds_the_session_under_the_profile_platform(make_context, tmp_path):
    (tmp_path / "source" / RECORDING).mkdir(parents=True)
    context = make_context(
        "ecephys", [tmp_path / "source"], stage=tmp_path / "stage", profile_extra='platform = "vrforaging"\n'
    )
    session_dir = tmp_path / "stage" / "vrforaging_786867_2026-07-08_10-12-00"
    (session_dir / "ecephys").mkdir(parents=True)

    status = get_session_status(context, resolve_recording(context, "latest"), subject_id="786867")

    assert status.session_dir == session_dir
    assert status.modalities == ("ecephys",)
