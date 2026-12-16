"""Ordered protocol regressions using an in-memory USB device, never an OS port."""

from collections import deque
from uuid import uuid4

import pytest

from flightmill.acquisition.service import AcquisitionService
from flightmill.protocol.models import parse_line, serialize_line
from flightmill.storage.trial_writer import discover_trials
from simulator.simulated_device import SimulatedDevice


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


class MemorySerial:
    opening = False
    loss_reason = None

    def __init__(self, port, device):
        self.port = port
        self.device = device
        self.connected = False
        self.frames = deque()
        self.commands = []
        self.before_write = lambda command: None
        self.response_filter = lambda messages: messages

    def open(self):
        self.connected = True

    def close(self):
        self.connected = False

    def emit(self, *messages):
        self.frames.extend(serialize_line(message) for message in messages)

    def write(self, raw):
        command = parse_line(raw)
        self.commands.append(command)
        self.before_write(command)
        self.emit(*self.response_filter(self.device.process(command)))

    def read(self):
        return self.frames.popleft() if self.frames else b""

    def tick(self):
        pass


@pytest.fixture
def armed(tmp_path):
    clock = Clock()
    device = SimulatedDevice(
        device_id="FM-MOCK-STATE-RECOVERY", clock=clock, hello_on_discovery=True,
    )
    device.firmware_version = "0.1.5-dev"
    device.boot()
    service = AcquisitionService(
        tmp_path, clock=clock,
        serial_factory=lambda port: MemorySerial(port, device),
        port_enumerator=lambda: [{"port": "MOCK9", "candidate": True}],
    )
    service.action("connect")
    service.action("arm")
    yield service, service.transport, device, clock, tmp_path
    service.close()


def test_lost_physical_start_fails_without_inventing_trial_time(armed):
    service, transport, device, clock, directory = armed
    device.physical_button(100)  # Drop only the trial_started notification.
    clock.now += 1
    transport.emit(device.heartbeat())
    service.tick()

    snapshot = service.snapshot()
    assert not snapshot["connected"] and not snapshot["ready"]
    assert snapshot["save_status"] == "incomplete"
    assert snapshot["trial"]["stop_reason"] == "missing_start_confirmation"
    assert snapshot["device_stop_confirmed"] is False
    assert any("physically stop or reset" in warning["message"] for warning in snapshot["warnings"])
    metadata = discover_trials(directory)[0]["metadata"]
    assert metadata["started_at_local_iso8601"] is None
    assert metadata["actual_duration_s"] is None
    assert snapshot["metrics"]["row_count"] == 0


def test_pending_start_keeps_its_existing_confirmation_deadline(armed):
    service, transport, device, clock, directory = armed
    transport.response_filter = lambda messages: [m for m in messages if m.type != "trial_started"]
    service.action("start")
    clock.now += 1
    transport.emit(device.heartbeat())
    service.tick()
    assert service.snapshot()["pending"]["action"] == "start"
    assert service.snapshot()["connected"]
    clock.now += 2.1
    transport.emit(device.heartbeat())
    service.tick()
    assert service.snapshot()["trial"]["stop_reason"] == "start_timeout"
    assert discover_trials(directory)[0]["metadata"]["started_at_local_iso8601"] is None


def test_arm_tolerates_an_inflight_sessionless_idle_heartbeat(armed):
    service, transport, device, _, _ = armed
    service.action("disarm")

    def idle_before_arm(command):
        if command.type == "arm":
            transport.emit(device.heartbeat())

    transport.before_write = idle_before_arm
    snapshot = service.action("arm", {"attempt": 2})
    assert snapshot["connected"] and snapshot["state"] == "ARMED"
    assert snapshot["pending"] is None


def test_missing_arm_notification_keeps_its_existing_deadline(armed):
    service, transport, device, clock, _ = armed
    service.action("disarm")
    transport.response_filter = lambda messages: [m for m in messages if m.type != "trial_armed"]
    service.action("arm", {"attempt": 2})
    clock.now += 1
    transport.emit(device.heartbeat())
    service.tick()
    assert service.snapshot()["connected"]
    assert service.snapshot()["pending"]["action"] == "arm"
    clock.now += 2.1
    transport.emit(device.heartbeat())
    service.tick()
    assert service.snapshot()["trial"]["stop_reason"] == "arm_timeout"


@pytest.mark.parametrize("missing_ack", [False, True])
def test_disarm_accepts_its_inflight_armed_heartbeat_until_confirmation(armed, missing_ack):
    service, transport, device, clock, directory = armed

    def heartbeat_before_disarm(command):
        if command.type == "disarm":
            transport.emit(device.heartbeat())

    transport.before_write = heartbeat_before_disarm
    if missing_ack:
        transport.response_filter = lambda messages: [
            m for m in messages if not (m.type == "ack" and m.command == "disarm")
        ]
    snapshot = service.action("disarm")
    if missing_ack:
        assert snapshot["connected"] and snapshot["pending"]["action"] == "disarm"
        assert service._writer is not None
        clock.now += 3
        transport.emit(device.heartbeat())
        service.tick()
        snapshot = service.snapshot()
    assert snapshot["connected"] and snapshot["state"] == "IDLE"
    assert snapshot["pending"] is None
    assert "unowned_trial" not in {warning["code"] for warning in snapshot["warnings"]}
    assert sum(command.type == "disarm" for command in transport.commands) == 1
    metadata = discover_trials(directory)[0]["metadata"]
    assert metadata["stop_reason"] == "disarmed_before_start"
    assert metadata["started_at_local_iso8601"] is None


def test_disarm_does_not_accept_another_sessions_armed_heartbeat(armed):
    service, transport, device, _, _ = armed

    def foreign_heartbeat(command):
        if command.type == "disarm":
            transport.emit(device.heartbeat().model_copy(update={"session_id": uuid4()}))

    transport.before_write = foreign_heartbeat
    snapshot = service.action("disarm")
    assert not snapshot["connected"]
    assert snapshot["trial"]["stop_reason"] == "session_mismatch"


def test_rejected_disarm_closes_and_retains_incomplete_evidence(armed):
    service, transport, device, _, directory = armed

    def start_before_disarm(command):
        if command.type == "disarm":
            device.physical_button(100)  # Lost notification; DISARM will be rejected.

    transport.before_write = start_before_disarm
    snapshot = service.action("disarm")
    assert not snapshot["connected"]
    assert snapshot["trial"]["stop_reason"] == "command_rejected"
    assert snapshot["device_stop_confirmed"] is False
    assert discover_trials(directory)[0]["incomplete"]


def test_disarm_timeout_retains_session_until_failure_is_recorded(armed):
    service, transport, device, clock, directory = armed
    transport.response_filter = lambda messages: []
    service.action("disarm")
    for seconds in (3, 1.1):
        clock.now += seconds
        transport.emit(device.heartbeat())
        service.tick()
    snapshot = service.snapshot()
    assert not snapshot["connected"] and snapshot["pending"] is None
    assert snapshot["trial"]["stop_reason"] == "disarm_timeout"
    assert discover_trials(directory)[0]["metadata"]["started_at_local_iso8601"] is None


def test_physical_start_racing_disarm_cannot_reopen_the_trial_writer(armed):
    service, transport, device, _, directory = armed

    def start_before_disarm(command):
        if command.type == "disarm":
            transport.emit(*device.physical_button(100))

    transport.before_write = start_before_disarm
    snapshot = service.action("disarm")
    assert not snapshot["connected"]
    assert snapshot["trial"]["stop_reason"] == "disarm_start_conflict"
    assert snapshot["device_stop_confirmed"] is False
    assert any("physically stop or reset" in warning["message"] for warning in snapshot["warnings"])
    assert service._writer is None
    assert discover_trials(directory)[0]["metadata"]["started_at_local_iso8601"] is None
