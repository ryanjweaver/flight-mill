"""Check portable paths and packaging without starting Flight Mill."""
import json
import shutil
from pathlib import Path

import pytest

from flightmill.desktop.packaged import portable_arguments
from scripts.build_windows_package import build_manifest, export_portable


@pytest.fixture
def package(tmp_path):
    folder = tmp_path / "installer"
    internal = folder / "FlightMill/_internal"
    internal.mkdir(parents=True)
    (internal / "python312.dll").write_bytes(b"fake library")
    (folder / "FlightMill/FlightMill.exe").write_bytes(b"fake executable")
    for name in ("LICENSE", "NOTICE", "PYTHON_LICENSE.txt", "THIRD_PARTY_NOTICES.txt"):
        (folder / name).write_text(name, encoding="ascii")
    (folder / "Install-FlightMill.cmd").write_text("installer only", encoding="ascii")
    manifest = build_manifest(folder, {"package_id": "test"})
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return folder


def test_portable_folder_follows_executable_and_keeps_trials(package, tmp_path, monkeypatch):
    root = tmp_path / "Portable App"
    export_portable(package, root)
    assert (root / "_internal/python312.dll").read_bytes() == b"fake library"
    assert (root / "NOTICE").read_text() == "NOTICE"
    assert (root / "Set-FlightMillShortcuts.ps1").is_file()
    assert not (root / "Install-FlightMill.cmd").exists()
    trials = root / "data/hardware_testing"
    assert list(trials.iterdir()) == []
    (trials / "trial.csv").write_bytes(b"private")
    relocated = tmp_path / "New location"
    shutil.move(root, relocated)
    monkeypatch.chdir(package)
    args = portable_arguments(relocated / "FlightMill.exe", ["--port", "9000"])
    assert args == ["--output-dir", str(relocated / "data/hardware_testing"), "--port", "9000"]
    assert (Path(args[1]) / "trial.csv").read_bytes() == b"private"


@pytest.mark.parametrize("args", [["--output-dir", "elsewhere"], ["--output-dir=elsewhere"]])
def test_explicit_output_has_priority(package, tmp_path, args):
    root = tmp_path / "portable"
    export_portable(package, root)
    assert portable_arguments(root / "FlightMill.exe", args) == args


def test_unmarked_executable_preserves_installed_defaults(package):
    assert portable_arguments(package / "FlightMill/FlightMill.exe", []) == []


def test_protect_existing_recordings(package, tmp_path):
    root = tmp_path / "existing"
    root.mkdir()
    trial = root / "test.csv"
    trial.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        export_portable(package, root)
    assert trial.read_bytes() == b"keep"
    assert list(root.iterdir()) == [trial]


def test_verify_before_copy(package, tmp_path):
    (package / "FlightMill/FlightMill.exe").write_bytes(b"changed")
    target = tmp_path / "destination"
    with pytest.raises(ValueError, match="missing or altered"):
        export_portable(package, target)
    assert not target.exists()


def test_package_cannot_contain_portable_output(package):
    with pytest.raises(ValueError, match="outside"):
        export_portable(package, package / "FlightMill/portable")
