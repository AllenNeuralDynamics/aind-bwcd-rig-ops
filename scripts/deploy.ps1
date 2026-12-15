# Install or upgrade rig-ops for the current user on a rig PC, then set up and check this machine.
# From a PowerShell window, with nothing else installed:
#   irm https://raw.githubusercontent.com/AllenNeuralDynamics/aind-bwcd-rig-ops/main/scripts/deploy.ps1 | iex
# From a checkout: powershell -ExecutionPolicy Bypass -File deploy.ps1 [-Version 0.2.0] [-Rig rig323-ephys]
# No `exit`: under `iex` it would close the operator's window.
param([string]$Version = "", [string]$Rig = "")
$ErrorActionPreference = "Stop"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "Installing uv..."
    powershell -ExecutionPolicy ByPass -NoProfile -Command "irm https://astral.sh/uv/install.ps1 | iex"
    if ($LASTEXITCODE -ne 0) { throw "uv install failed" }
    # The installer adds uv to the user PATH, which only new windows see.
    $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}

$spec = if ($Version) { "aind-bwcd-rig-ops==$Version" } else { "aind-bwcd-rig-ops" }
# Python 3.13: aind-data-schema caps pydantic below 2.12, which has no Python 3.14 wheels.
uv tool install --python 3.13 --upgrade $spec
if ($LASTEXITCODE -ne 0) { throw "uv tool install failed" }
uv tool update-shell

$rigOps = Join-Path (uv tool dir --bin) "rig-ops.exe"
$rigArgs = if ($Rig) { @("--rig", $Rig) } else { @() }
$config = if ($env:AIND_RIG_OPS_CONFIG) { $env:AIND_RIG_OPS_CONFIG } else { "$env:ProgramData\AIND\rig-ops\rig.toml" }
if (-not (Test-Path $config)) {
    & $rigOps init @rigArgs
    if ($LASTEXITCODE -ne 0) { throw "rig-ops init failed; if the rig was not detected, rerun with -Rig <name>" }
    Write-Host "Correct the recording folders in the config, save it, and close Notepad to continue."
    Start-Process notepad.exe -ArgumentList "`"$config`"" -Wait
}

& $rigOps preflight @rigArgs
if ($LASTEXITCODE -eq 0) {
    Write-Host "rig-ops is ready. Open a new window to use the rig-ops command."
} else {
    Write-Warning "Fix each FAIL line above (the config is $config), then run: rig-ops preflight"
}
