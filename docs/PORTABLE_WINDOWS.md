# Flight Mill in one folder

Use a local writable folder on 64-bit Windows 11 with .NET Framework and the
Microsoft Edge WebView2 Runtime installed. Python and the app libraries are bundled.
The normal installer remains available for machines that need prerequisite setup.

## Run and save

Open `FlightMill.exe`. Keep `_internal` and the `FlightMill.portable` marker
beside it. With the marker present, the app opens its archive and saves trials
in `data\hardware_testing` under this folder. A different working directory
does not change the location. An explicit `--output-dir` still takes priority.
Check the output folder in Instrument settings before recording.

Close the app before moving the folder or backing up recordings. Copy the
entire folder together. To migrate from another setup, copy the contents of
the old trial directory into the empty `data\hardware_testing` directory.
Keep the CSV, metadata, protocol, journals and any companion files together.
Check the archive before retiring the previous copy.

## Create or refresh shortcuts

From PowerShell in the portable folder, run
`./Set-FlightMillShortcuts.ps1 -Desktop` to create shortcuts here and on
the Desktop. After moving the folder, inspect any existing Flight Mill shortcuts
and add `-Replace` to update their targets. The optional `-AlsoIn` parameter
accepts additional existing directories. These shortcuts start the bundled
executable without needing a source checkout.

## Check a build

Run the following in PowerShell from this folder. The command checks the
bundled runtime, app resources and Windows bridge without opening a window
or accessing a device.

```powershell
$check = Start-Process -FilePath .\FlightMill.exe -WindowStyle Hidden -Wait -PassThru -ArgumentList '--self-check --report self-check.json'
$check.ExitCode
Get-Content .\self-check.json
```

Expect exit code 0 and an `ok` value of `true`. Keep the report private.
It contains local paths. The portable folder also contains private trial data
once you start using it. Share source changes separately.
