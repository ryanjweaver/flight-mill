# Windows installation

[Preview 2](https://github.com/ryanjweaver/flight-mill/releases/tag/v0.2.0-preview.2)
offers two packages with the same application and fixes for trial recovery,
shutdown, USB reconnects and archive notes. Pick one for Windows 11 x64.

- [**Portable ZIP**](https://github.com/ryanjweaver/flight-mill/releases/download/v0.2.0-preview.2/FlightMill-Windows11-x64-Portable-Preview2.zip) keeps the app and trials together.
  Use **Extract All** in a fresh, writable local folder outside cloud sync.
  Open `FlightMill.exe` inside `Flight_Mill_Software` and leave the
  `FlightMill.portable` marker beside it. Trials go to `data\hardware_testing`
  in that folder. This edition requires .NET Framework 4.8 or later and WebView2.
  See [portable setup](PORTABLE_WINDOWS.md) for shortcuts and archive migration.
- [**Windows installer ZIP**](https://github.com/ryanjweaver/flight-mill/releases/download/v0.2.0-preview.2/FlightMill-Windows11-x64-Preview2.zip) checks the Windows
  prerequisites, creates Desktop and Start menu shortcuts and uses the usual
  Documents trial directory. Follow the steps below for this edition.

**Upgrading** — Close Flight Mill and back up the complete trial directory.
Extract to a new folder. The portable archive starts empty. Check the output
path in Instrument settings before you record. Each ZIP has a SHA-256 file
on the release page. Both editions are unsigned.

## Where to extract the standard installer

Use **Extract All** into a local folder outside OneDrive or another cloud-sync
folder, for example **C:\FlightMillInstall**. If that location is not writable,
enter **%LOCALAPPDATA%** in File Explorer's address bar, create **FlightMillSetup**
there, and extract into it. Keep all files together.

Avoid a OneDrive-backed Desktop or Documents folder for extraction. The ZIP may
be stored anywhere; the extracted folder is what the installer checks.
If setup reports **Package paths must not contain links or junctions**, extract
a fresh copy into the local folder above. OneDrive placeholders can carry the
reparse-point metadata that this check rejects. The installed Desktop shortcut
may stay on Desktop, including a OneDrive-backed Desktop.

## Install

1. Use Windows 11 on Intel/AMD x64.
2. Run **Install-FlightMill.cmd** from the extracted directory.
3. Wait for **Flight Mill installed successfully** and the dependency check.
4. Open the newly created Flight Mill shortcut.

Python, application libraries, native bridge DLLs and GUI assets are bundled.
The installer checks .NET Framework 4.8 or later and WebView2 registration. If
WebView2 is missing it downloads Microsoft's installer, verifies its signature,
installs it and rechecks registration. Internet is needed for that download.
A damaged/missing .NET Windows component produces repair guidance.

Setup verifies package file paths, sizes and SHA-256 hashes. It installs per-user
under `%LOCALAPPDATA%\Programs\FlightMill\<package-id>` and runs a noninteractive
self-check before creating shortcuts. Existing builds and recordings remain in
place. Re-running an identical verified package can reuse its installation.
The application does not open automatically during installation.

The Flight Mill executable and wrapper are unsigned. If your organization blocks
them, retain the message and consult IT. Installation logs are under
`%LOCALAPPDATA%\FlightMill\InstallLogs`.

## Connect

Plug in the supported device and open the new shortcut. Select USB serial device
and click **Connect selected source** once. Expect ready/IDLE with your device ID,
firmware **0.1.5-dev** and **Protocol 1**, without handshake errors. Windows may
assign a different COM port; use Find serial ports if necessary.

Firmware 0.1.5 supports ordinary connection even when the device was plugged in
before the app opened. **Connect after USB reconnect** remains a guided recovery
path. Moving an already working 0.1.5 device does not require reflashing.

Standard installations use your actual `Documents\FlightMill\Trials` folder,
including Windows folder redirection. Instrument settings can choose another
folder. Keep one application in control of a device and recording directory.

## Verification and scope

The operator reported that all three checks passed on the portable build.
Both downloads contain the same 402 runtime files as that build. Installation
of Preview 2 on a second computer has yet to be verified.

Each extracted package passed its noninteractive self-check for 17 modules
and seven interface resources. All 37 packaging and startup tests and 64
mocked installer checks passed. The
[release manifest](windows-preview-release.json) records the source commit
and SHA-256 digests for the downloads.

See [the quick-start text](WINDOWS_PACKAGE_QUICK_START.txt) for grouped checks
on additional computers, and [the developer guide](DEVELOPER_GUIDE.md) to build.

## License

Copyright 2026 Ryan Weaver. [PolyForm Noncommercial License 1.0.0](../LICENSE),
with scope in [NOTICE](../NOTICE). Third-party components retain their own terms.
The release contains project, Python and dependency notices.
