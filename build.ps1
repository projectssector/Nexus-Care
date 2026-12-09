# Builds dist\NexusCare-Setup-<version>.exe  (needs Python 3.10+ and Inno Setup 6)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m pip install -r requirements.txt
python nexus_icon.py                                   # regenerates icon.ico
python -m PyInstaller --onefile --windowed --name NexusCare --icon icon.ico --noconfirm nexuscare.py
if ($LASTEXITCODE) { throw "PyInstaller failed" }
$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 not found: winget install JRSoftware.InnoSetup" }
& $iscc installer\NexusCare.iss
if ($LASTEXITCODE) { throw "installer build failed" }
Get-ChildItem dist
