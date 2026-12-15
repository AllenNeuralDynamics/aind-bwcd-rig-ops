# Install or upgrade rig-ops for the current user on a rig PC, then check this machine's setup.
# Usage: powershell -ExecutionPolicy Bypass -File deploy.ps1 [-Version 0.2.0]
param([string]$Version = "")
$ErrorActionPreference = "Stop"

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    throw "uv was not found. Install it first: https://docs.astral.sh/uv/getting-started/installation/"
}

$spec = if ($Version) { "aind-bwcd-rig-ops==$Version" } else { "aind-bwcd-rig-ops" }
# Python 3.13: aind-data-schema caps pydantic below 2.12, which has no Python 3.14 wheels.
uv tool install --python 3.13 --upgrade $spec
if ($LASTEXITCODE -ne 0) { throw "uv tool install failed" }
uv tool update-shell

$rigOps = Join-Path (uv tool dir --bin) "rig-ops.exe"
$config = if ($env:AIND_RIG_OPS_CONFIG) { $env:AIND_RIG_OPS_CONFIG } else { "C:\ProgramData\AIND\rig-ops\rig.toml" }
if (-not (Test-Path $config)) {
    Write-Warning "No machine config at $config."
    Write-Warning "Copy this rig's example from https://github.com/AllenNeuralDynamics/aind-bwcd-rig-ops/tree/main/examples there, correct its paths, then run: rig-ops preflight"
    exit 1
}
& $rigOps preflight
exit $LASTEXITCODE
