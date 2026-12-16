#requires -Version 5.1
[CmdletBinding()]
param(
    [switch]$Desktop,
    [string[]]$AlsoIn = @(),
    [switch]$Replace
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = $PSScriptRoot
$exe = Join-Path $root 'FlightMill.exe'
foreach ($name in @('FlightMill.exe', 'FlightMill.portable', '_internal\python312.dll')) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $name) -PathType Leaf)) {
        throw "Incomplete portable folder. Missing $name"
    }
}
$folders = @($root) + $AlsoIn
if ($Desktop) { $folders += [Environment]::GetFolderPath('DesktopDirectory') }
$shell = New-Object -ComObject WScript.Shell
try {
    $paths = foreach ($folder in $folders) {
        if (-not (Test-Path -LiteralPath $folder -PathType Container)) {
            throw "Missing shortcut location: $folder"
        }
        $parent = (Resolve-Path -LiteralPath $folder).ProviderPath
        $link = Join-Path $parent 'Flight Mill.lnk'
        if (Test-Path -LiteralPath $link) {
            $existing = Get-Item -LiteralPath $link -Force
            if ($existing.PSIsContainer -or ($existing.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Cannot replace a directory or link: $link"
            }
            $old = $shell.CreateShortcut($link)
            if (-not $Replace -and ($old.TargetPath -ne $exe -or $old.Arguments)) {
                throw "Shortcut already exists. Inspect it before using -Replace: $link"
            }
        }
        $link
    }
    foreach ($path in ($paths | Sort-Object -Unique)) {
        $shortcut = $shell.CreateShortcut($path)
        $shortcut.TargetPath = $exe
        $shortcut.WorkingDirectory = $root
        $shortcut.Arguments = ''
        $shortcut.IconLocation = "$exe,0"
        $shortcut.Description = 'Flight Mill - recordings in data\hardware_testing'
        $shortcut.Save()
        $check = $shell.CreateShortcut($path)
        if ($check.TargetPath -ne $exe -or $check.WorkingDirectory -ne $root -or $check.Arguments) {
            throw "Shortcut verification failed: $path"
        }
        Write-Output $path
    }
}
finally {
    [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($shell)
}
