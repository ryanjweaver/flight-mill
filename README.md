# Flight Mill

Windows acquisition software and ESP32-S3 firmware for a single-channel flight mill.

Flight Mill connects over USB, records accepted revolutions with device timestamps,
and saves raw CSV data with metadata, protocol logs and integrity information.
The desktop provides trial setup, a live trace, an archive and a simulator.

## See Flight Mill

![Flight Mill trial workspace with trial setup, live flight trace and acquisition controls](docs/media/flightmill-main.png)

### Simulation in action

![A live simulated flight trace with changing speed, distance and revolution count](docs/media/flightmill-simulation.gif)

*Built-in simulation with synthetic data, shown at its original speed.*

## Install on Windows

Choose one [Preview 2](https://github.com/ryanjweaver/flight-mill/releases/tag/v0.2.0-preview.2) download for Windows 11 on Intel or AMD x64.
Both ZIPs include Python and all application libraries. Use **Extract All**
to a new local folder outside OneDrive or other cloud sync.

| Download | Start Flight Mill | Default trial folder |
| --- | --- | --- |
| [**Portable ZIP**](https://github.com/ryanjweaver/flight-mill/releases/download/v0.2.0-preview.2/FlightMill-Windows11-x64-Portable-Preview2.zip) | Open `FlightMill.exe` inside `Flight_Mill_Software`. | `data\hardware_testing` inside the app folder |
| [**Windows installer ZIP**](https://github.com/ryanjweaver/flight-mill/releases/download/v0.2.0-preview.2/FlightMill-Windows11-x64-Preview2.zip) | Run `Install-FlightMill.cmd`, then open the new Desktop shortcut. | `Documents\FlightMill\Trials` |

Choose **Portable** to keep Flight Mill and recordings together. The computer
needs .NET Framework 4.8 or later and the Microsoft Edge WebView2 Runtime.
The **Windows installer** checks these components and installs WebView2 if
needed. That download requires internet access. Both editions are unsigned.

Before upgrading, close Flight Mill and back up the entire trial directory.
See the [installation guide](docs/WINDOWS_DISTRIBUTION.md) and
[portable setup](docs/PORTABLE_WINDOWS.md) for shortcuts and archive migration.
GitHub's **Code > Download ZIP** provides the developer source files.

## Connect and run a trial

1. Plug the compatible flight mill into USB, then open the app.
2. Select **USB serial device**, choose its port if necessary, and click
   **Connect selected source**. Expect ready/IDLE, a device ID, firmware
   **0.1.5-dev**, and **Protocol 1**.
3. Enter the Trial setup fields and optional **Trial duration**, then validate.
4. Confirm instrument settings, arm, start, and stop the trial. Wait for saving
   to complete before starting a new trial or using the saved bundle.

**Connect after USB reconnect** provides guided unplug/replug recovery.
Firmware 0.1.5-dev supports connecting after the device has already been plugged
in for some time. Older firmware 0.1.4-dev has a finite boot-hello buffer and may
require guided reconnect. Moving a tested 0.1.5 device to another computer does
not require flashing it again.

Check the trial folder in Instrument settings before recording. Back up the
entire recording folder, including metadata, protocol files and journals.

## Develop

See the [developer guide](docs/DEVELOPER_GUIDE.md),
[firmware guide](firmware/README.md), [Protocol 1](protocol/SERIAL_PROTOCOL_V1.md),
and [data dictionary](docs/DATA_DICTIONARY.md).
Simulation is available for [practice without hardware](docs/SIMULATION_QUICK_START.md).

This repository starts from the accepted working-tree source, including the
GUI and connectivity fixes. Local recordings, machine-specific flash helpers,
private diagnostic history and development environments are not included.

## License

Copyright 2026 Ryan Weaver. [PolyForm Noncommercial License 1.0.0](LICENSE).
Academic research, teaching and other permitted noncommercial uses are free.
The license expressly permits educational institutions and public research
organizations regardless of funding source. Uses outside its permitted purposes
require a separate license from the owner.

This is source-available software with noncommercial terms. Third-party
components retain their original licenses; see [NOTICE](NOTICE) and
[dependency notices](app/packaging/THIRD_PARTY_NOTICES.txt).
Research data and publications are not relicensed merely by using Flight Mill.
