"""Tests for rig computer identity and rig self-detection."""

import json

import pytest

from aind_bwcd_rig_ops import computers, rigs

REGISTRY = {
    "rig_ids": {"ND_Ephys.2": ["ND_Ephys.2-Ephys", "ND_Ephys.2-Beh"]},
    "comp_ids": {
        "ND_Ephys.2-Ephys": {"hostname": "W10DT714321.corp.alleninstitute.org"},
        "ND_Ephys.2-Beh": {"hostname": "W10DT714322"},
        "FRG.3-C": {"hostname": "W10DT999999"},
    },
}


def test_identify_matches_on_the_short_hostname_ignoring_case():
    identity = computers.identify("w10dt714321", registry=REGISTRY)

    assert identity.computer_id == "ND_Ephys.2-Ephys"


def test_identify_strips_the_domain_from_the_queried_hostname():
    identity = computers.identify("W10DT714322.corp.alleninstitute.org", registry=REGISTRY)

    assert identity.computer_id == "ND_Ephys.2-Beh"


def test_identify_rejects_an_unregistered_hostname():
    with pytest.raises(LookupError, match="not in the computer registry"):
        computers.identify("some-laptop", registry=REGISTRY)


def test_identify_rejects_a_registry_without_comp_ids():
    with pytest.raises(computers.RegistryUnavailable, match="comp_ids"):
        computers.identify("W10DT714321", registry={"rig_ids": {}})


def test_hostname_for_returns_the_registered_name():
    assert computers.hostname_for("ND_Ephys.2-Beh", registry=REGISTRY) == "W10DT714322"


def test_hostname_for_rejects_an_unknown_computer_id():
    with pytest.raises(LookupError, match="no hostname"):
        computers.hostname_for("ND_Ephys.9-Beh", registry=REGISTRY)


def test_fetch_registry_wraps_a_failure_to_read(tmp_path):
    missing = (tmp_path / "absent.json").as_uri()

    with pytest.raises(computers.RegistryUnavailable, match="could not read the computer registry"):
        computers.fetch_registry(missing)


def test_fetch_registry_wraps_unparsable_content(tmp_path):
    junk = tmp_path / "junk.json"
    junk.write_text("not json")

    with pytest.raises(computers.RegistryUnavailable, match="could not read the computer registry"):
        computers.fetch_registry(junk.as_uri())


def test_fetch_registry_rejects_a_json_document_that_is_not_an_object(tmp_path):
    doc = tmp_path / "array.json"
    doc.write_text("[]")

    with pytest.raises(computers.RegistryUnavailable, match="not a JSON object"):
        computers.fetch_registry(doc.as_uri())


def test_fetch_registry_reads_a_json_document(tmp_path):
    doc = tmp_path / "registry.json"
    doc.write_text(json.dumps(REGISTRY))

    assert computers.fetch_registry(doc.as_uri()) == REGISTRY


def test_local_hostname_has_no_domain():
    assert "." not in computers.local_hostname()


def test_detect_rig_picks_the_modality_of_the_machine_it_runs_on(monkeypatch):
    monkeypatch.setattr(computers, "local_hostname", lambda: "W10DT714322")

    rig = rigs.detect_rig(registry=REGISTRY)

    assert (rig.name, rig.modality) == ("rig323-behavior", "behavior")


def test_detect_rig_rejects_a_registered_machine_that_is_not_a_rig(monkeypatch):
    monkeypatch.setattr(computers, "local_hostname", lambda: "W10DT999999")

    with pytest.raises(ValueError, match="not a configured rig"):
        rigs.detect_rig(registry=REGISTRY)


def test_resolve_rig_prefers_an_explicit_name_over_detection(monkeypatch):
    def fail() -> str:
        raise AssertionError("detection must not run when a rig is named")

    monkeypatch.setattr(computers, "local_hostname", fail)

    assert rigs.resolve_rig("rig323-ephys").name == "rig323-ephys"


def test_resolve_rig_says_to_pass_rig_when_detection_fails(monkeypatch):
    monkeypatch.setattr(computers, "local_hostname", lambda: "some-laptop")

    with pytest.raises(ValueError, match="pass --rig explicitly"):
        rigs.resolve_rig(registry=REGISTRY)
