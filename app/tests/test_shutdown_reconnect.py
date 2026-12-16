"""SOFTWARE ONLY: close/reopen against one persistent in-memory device boot."""

import threading

import pytest

from flightmill.acquisition.state import TrialState
from flightmill.protocol.models import parse_line
from flightmill.storage.trial_writer import discover_trials
from test_late_connection import PoweredEndpoint
from test_serial_acquisition import Clock, make_service, pump


@pytest.mark.parametrize("close_phase", ["RECORDING", "COMPLETE", "DISARM_PENDING"])
def test_shutdown_returns_owned_device_to_idle_before_reopen(tmp_path, close_phase):
    clock = Clock()
    endpoint = PoweredEndpoint(clock, delay_seconds=1)
    service = make_service(tmp_path, endpoint, clock)
    reopened = None
    release = None
    try:
        service.action("connect")
        pump(service, lambda s: s["ready"])
        service.action("arm", {"species_code": "SOFTWARE"})
        pump(service, lambda s: s["state"] == "ARMED" and not s["pending"])
        service.action("start")
        pump(service, lambda s: s["state"] == "RECORDING")
        endpoint.emit(endpoint.device.emit_event(0))
        pump(service, lambda s: s["metrics"]["row_count"] == 1)
        clock.advance(1)
        saved_before_close = None
        if close_phase != "RECORDING":
            service.action("stop")
            pump(service, lambda s: s["save_status"] == "saved")
            saved_before_close = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
        if close_phase == "DISARM_PENDING":
            held_responses = []

            def delay_disarm_ack(messages):
                held_responses.extend(messages)
                return []

            endpoint.response_filter = delay_disarm_ack
            service.action("disarm")
            pump(service, lambda s: bool(held_responses))
            assert service.snapshot()["pending"]["action"] == "disarm"
            endpoint.response_filter = lambda messages: messages
            release = threading.Timer(0.03, lambda: endpoint.emit(*held_responses))
            release.start()

        service.close()

        assert endpoint.device.machine.state == TrialState.IDLE
        assert endpoint.device.machine.session_id is None
        assert sum(c.type == "stop" for c in endpoint.writes) == 1
        assert sum(c.type == "disarm" for c in endpoint.writes) == 1
        trial, = discover_trials(tmp_path)
        assert trial["status"] == "complete"
        assert trial["row_count"] == 1
        assert trial["metadata"]["actual_duration_s"] == 1
        if saved_before_close is not None:
            assert saved_before_close == {p.name: p.read_bytes() for p in tmp_path.iterdir()}

        reopened = make_service(tmp_path, endpoint, clock)
        reopened.action("connect")
        state = pump(reopened, lambda s: s["ready"])
        assert state["state"] == "IDLE"
        assert state["device"]["boot_id"] == endpoint.initial_hello.boot_id
        assert endpoint.device._boot_number == 1
        assert endpoint.open_count == 2
        assert sum(c.type == "disarm" for c in endpoint.writes) == 1
    finally:
        if release is not None:
            release.join()
        service.close()
        if reopened is not None:
            reopened.close()


@pytest.mark.parametrize("failure", ["write_error", "rejected"])
def test_shutdown_disarm_failure_preserves_saved_trial(tmp_path, monkeypatch, failure):
    clock = Clock()
    endpoint = PoweredEndpoint(clock, delay_seconds=1)
    service = make_service(tmp_path, endpoint, clock)
    try:
        service.action("connect")
        pump(service, lambda s: s["ready"])
        service.action("arm", {"species_code": "SOFTWARE"})
        pump(service, lambda s: s["state"] == "ARMED" and not s["pending"])
        service.action("start")
        pump(service, lambda s: s["state"] == "RECORDING")
        clock.advance(1)
        service.action("stop")
        pump(service, lambda s: s["save_status"] == "saved")
        before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
        terminal = service.snapshot()["trial"]
        attempts = []

        def failed_write(raw):
            attempts.append(parse_line(raw).type)
            raise OSError("SOFTWARE ONLY: injected disconnect during shutdown")

        if failure == "write_error":
            monkeypatch.setattr(service.transport, "write", failed_write)
        else:
            def reject(command):
                attempts.append(command.type)
                return [endpoint.device._state_error(command)]

            monkeypatch.setattr(endpoint.device, "process", reject)
        service.close()
        assert attempts == ["disarm"]
        assert not service.transport.connected
        state = service.snapshot()
        assert state["save_status"] == "saved"
        assert state["trial"] == terminal
        assert any(w["code"] == "shutdown_disarm_unconfirmed" for w in state["warnings"])
        assert before == {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    finally:
        service.close()
