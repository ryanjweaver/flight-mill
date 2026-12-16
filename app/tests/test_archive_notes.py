"""Archive note recovery uses synthetic files only; no device or UI is opened."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest

from flightmill.acquisition.calculations import circumference_m
from flightmill.acquisition.service import AcquisitionService
from flightmill.storage.metadata import TrialMetadata
from flightmill.storage.naming import TrialName
from flightmill.storage.trial_writer import TrialWriter


NOTE = {"time": "2026-09-08T10:00:02+00:00", "elapsed_s": 2.0,
        "text": "Synthetic observation: bee begins rest"}
NAME = TrialName("TEST", "notes", 1, "A1", 1)


def write_trial(directory: Path, *, source: str, complete: bool = True) -> Path:
    session = uuid4()
    created = datetime(2026, 9, 8, 10, tzinfo=timezone.utc)
    metadata = TrialMetadata(
        trial_uuid=session, session_id=session, created_at_local_iso8601=created,
        species_code=NAME.species_code, trial_type=NAME.trial_type,
        trial_number=NAME.trial_number, well_id=NAME.well_id, attempt=NAME.attempt,
        circumference_m=circumference_m(0.10), device_id="FM-SYNTHETIC-NOTE-TEST",
        exact_esp32s3_dev_board_model="Synthetic test; no physical board",
        firmware_version="0.1.5-dev", application_version="0.2.0.dev0",
        serial_port="SYNTHETIC", baud_rate=115200,
    )
    writer = TrialWriter.create(directory, NAME, metadata,
                                {} if source == "simulation" else None, source=source)
    writer.log_action("note", NOTE, NOTE["elapsed_s"])
    if complete:
        final = TrialMetadata.model_validate({**metadata.model_dump(),
            "started_at_local_iso8601": created,
            "stopped_at_local_iso8601": created + timedelta(seconds=3),
            "actual_duration_s": 3, "stop_reason": "host_stop", "incomplete": False,
            "raw_csv_sha256": writer.raw_sha256(),
        })
        writer.finalize(final)
    else:
        writer.abort(metadata.model_copy(update={"stop_reason": "test_interruption"}))
    return directory / f"{NAME.base}_protocol{'' if complete else '.partial'}.jsonl"


def recovered_trial(directory: Path) -> dict:
    service = AcquisitionService(directory)
    try:
        return service.snapshot()["recent_trials"][0]
    finally:
        service.close()


@pytest.mark.parametrize("source", ["serial", "simulation"])
@pytest.mark.parametrize("complete", [False, True])
def test_restart_restores_notes_once_without_changing_bundle(tmp_path, source, complete):
    write_trial(tmp_path, source=source, complete=complete)
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    trial = recovered_trial(tmp_path)
    assert trial["notes"] == [NOTE]
    assert trial["acquisition_mode"] == source
    assert trial["incomplete"] is not complete
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == before


def test_serial_notes_survive_a_subsequent_arm(tmp_path):
    write_trial(tmp_path, source="serial")
    service = AcquisitionService(tmp_path)
    try:
        service.action("select_source", {"source": "simulation"})
        service.action("connect")
        snapshot = service.action("arm", {"species_code": "NEW", "attempt": 2})
        archived = next(trial for trial in snapshot["recent_trials"]
                        if trial["acquisition_mode"] == "serial")
        assert archived["notes"] == [NOTE]
        assert snapshot["trial"]["notes"] == []
    finally:
        service.close()


def test_recovery_skips_bad_records_and_device_payloads_but_keeps_later_notes(tmp_path):
    protocol = write_trial(tmp_path, source="serial", complete=False)
    second = {**NOTE, "time": "2026-09-08T10:00:03+00:00", "elapsed_s": 3.0}
    records = [
        {"kind": "protocol", "action": "note", "details": NOTE},
        {"kind": "protocol", "text": json.dumps({"kind": "action", "action": "note",
                                                   "details": NOTE})},
        {"kind": "action", "action": "note", "details": None},
        {"kind": "action", "action": "note", "details": {"text": ["not text"]}},
        {"kind": "action", "action": "note", "details": {**NOTE, "elapsed_s": "NaN"}},
        {"kind": "action", "action": "note", "details": {**NOTE, "elapsed_s": -1}},
        {"kind": "action", "action": "note", "details": NOTE},
    ]
    content = b"not JSON\n\xff\n" + b"\n".join(json.dumps(row).encode() for row in records)
    content += b'\n{"kind":"action","action":"note","junk":"' + b"x" * 100_000 + b'"}\n'
    content += json.dumps({"kind": "action", "action": "note", "details": second}).encode()
    content += b'\n{"kind":"action","action":"note","details":'
    protocol.write_bytes(content)
    assert recovered_trial(tmp_path)["notes"] == [NOTE, second]
    assert protocol.read_bytes() == content


@pytest.mark.parametrize("protocol_contents", [None, b"broken log\n", b'{"kind":"protocol"}\n'])
def test_legacy_simulation_manifest_is_a_fallback(tmp_path, protocol_contents):
    protocol = write_trial(tmp_path, source="simulation")
    if protocol_contents is None:
        protocol.unlink()
    else:
        protocol.write_bytes(protocol_contents)
    assert recovered_trial(tmp_path)["notes"] == [NOTE]


def test_legacy_manifest_skips_invalid_actions_and_uses_envelope_timestamp(tmp_path):
    protocol = write_trial(tmp_path, source="simulation")
    protocol.unlink()
    manifest_path = tmp_path / f"{NAME.base}_simulation.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["actions"] = [None, "note", {"action": "note"},
        {"kind": "action", "action": "note", "at": NOTE["time"],
         "elapsed_s": NOTE["elapsed_s"], "details": {"text": NOTE["text"]}}]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    assert recovered_trial(tmp_path)["notes"] == [NOTE]


def test_protocol_notes_are_authoritative_without_deduplicating_real_repeats(tmp_path):
    protocol = write_trial(tmp_path, source="simulation")
    with protocol.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps({"kind": "action", "action": "note", "details": NOTE}) + "\n")
    assert recovered_trial(tmp_path)["notes"] == [NOTE, NOTE]


def test_serial_archive_never_recovers_notes_from_a_foreign_simulation_manifest(tmp_path):
    protocol = write_trial(tmp_path, source="serial")
    protocol.write_bytes(b"broken log\n")
    (tmp_path / f"{NAME.base}_simulation.json").write_text(json.dumps({
        "acquisition_mode": "simulation",
        "actions": [{"kind": "action", "action": "note", "details": NOTE}],
    }), encoding="utf-8")
    trial = recovered_trial(tmp_path)
    assert trial["notes"] == []
    assert trial["acquisition_mode"] == "serial"
    assert trial["incomplete"]
