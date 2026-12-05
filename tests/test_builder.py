"""Tests for the acquisition-builder wrapper."""

from typing import Any

from aind_acquisition_builder.profiles import BehaviorProfile

from aind_bwcd_rig_ops import builder
from aind_bwcd_rig_ops.builder import push_rig_recording
from aind_bwcd_rig_ops.discovery import resolve_recording
from tests.conftest import INSTRUMENT_ID


def test_push_wrapper_passes_the_assembled_profile_and_chosen_recording(monkeypatch, make_context, tmp_path):
    (tmp_path / "recordings" / "786867_2026-07-08_10-12-00").mkdir(parents=True)
    context = make_context("behavior")
    candidate = resolve_recording(context, "latest")
    captured: dict[str, Any] = {}

    def fake_push_recording(profile: object, **kwargs: object) -> str:
        captured["profile"] = profile
        captured.update(kwargs)
        return "result"

    monkeypatch.setattr(builder, "push_recording", fake_push_recording)

    result = push_rig_recording(
        context,
        candidate,
        subject_id="786867",
        dry_run=True,
        start_time="2026-07-08_10-12-00",
        peer_lead_minutes=240,
        peer_lag_minutes=10,
    )

    assert result == "result"
    assert isinstance(captured["profile"], BehaviorProfile)
    assert captured["profile"].instrument_id == INSTRUMENT_ID
    assert captured["subject_id"] == "786867"
    assert captured["recording"] == "786867_2026-07-08_10-12-00"
    assert captured["dry_run"] is True
    assert captured["start_time"] == "2026-07-08_10-12-00"
    assert captured["peer_lead_minutes"] == 240
    assert captured["peer_lag_minutes"] == 10
