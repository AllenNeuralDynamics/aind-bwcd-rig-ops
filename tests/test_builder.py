"""Tests for the acquisition-builder wrapper."""

from typing import Any

from aind_acquisition_builder.profiles import BehaviorProfile

from aind_bwcd_rig_ops import builder
from aind_bwcd_rig_ops.builder import push_rig_recording
from aind_bwcd_rig_ops.discovery import resolve_recording


def test_push_wrapper_transfers_the_chosen_recording_with_the_assembled_profile(monkeypatch, make_context, tmp_path):
    (tmp_path / "recordings" / "786867_2026-07-08_10-12-00").mkdir(parents=True)
    context = make_context("behavior")
    candidate = resolve_recording(context, "latest")
    captured: dict[str, Any] = {}

    def fake_transfer_recording(profile: object, **kwargs: object) -> str:
        captured["profile"] = profile
        captured.update(kwargs)
        return "result"

    monkeypatch.setattr(builder, "transfer_recording", fake_transfer_recording)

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
    assert captured["subject_id"] == "786867"
    assert captured["recording"] == "786867_2026-07-08_10-12-00"
    assert captured["dry_run"] is True
    assert captured["start_time"] == "2026-07-08_10-12-00"
    assert captured["peer_lead_minutes"] == 240
    assert captured["peer_lag_minutes"] == 10
