param(
    [ValidateSet('Verify','Install','Doctor','Demo','UI','Rollback','Uninstall')]
    [string]$Action = 'Verify',
    [string]$HomeDir = (Join-Path $env:LOCALAPPDATA 'AXI-Research')
)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$HomeDir = [IO.Path]::GetFullPath($HomeDir)
function Get-AxiHash([string]$FileName) {
    $Algorithm = [System.Security.Cryptography.SHA256]::Create()
    try {
        $Stream = [IO.File]::OpenRead($FileName)
        try {
            return [BitConverter]::ToString($Algorithm.ComputeHash($Stream)).Replace('-', '').ToLowerInvariant()
        } finally { $Stream.Dispose() }
    } finally { $Algorithm.Dispose() }
}
$Manifest = Get-Content -LiteralPath (Join-Path $PSScriptRoot 'manifest.json') -Raw | ConvertFrom-Json
$Names = @($Manifest.PSObject.Properties | ForEach-Object { $_.Name })
foreach ($Required in @('axi.pyz','operate.ps1','OFFLINE.md','AXI-Pocket.html','portable.py','verify-portable.ps1')) {
    if ($Names -cnotcontains $Required) { throw 'Required member missing' }
}
foreach ($Entry in $Manifest.PSObject.Properties) {
    if ($Entry.Name -cnotmatch '^(portable\.py|verify-portable\.ps1|AXI-Pocket\.html|axi\.pyz|operate\.ps1|OFFLINE\.md|benchmarks/backend40/(requests\.json|oracle\.json|reference\.json|README\.md)|fixtures/[A-Za-z0-9_.-]+\.json)\z') { throw 'Unexpected member' }
    if ($Entry.Value -isnot [string] -or $Entry.Value -cnotmatch '^[0-9a-f]{64}\z') { throw 'Invalid checksum' }
    $Actual = Get-AxiHash (Join-Path $PSScriptRoot $Entry.Name)
    if ($Actual -ne $Entry.Value) { throw 'Checksum mismatch' }
}
if ($Action -eq 'Verify') { Write-Output 'Verified package contents'; return }
$Current = Join-Path $HomeDir 'active.txt'
$Prior = Join-Path $HomeDir 'previous.txt'
$Version = $Manifest.'axi.pyz'
if ($Version -notmatch '^[a-f0-9]{64}$') { throw 'Missing executable hash' }
function Get-AxiProgram([string]$Digest) {
    if ($Digest -notmatch '^[a-f0-9]{64}$') { throw 'Bad version pointer' }
    $Target = Join-Path $HomeDir ($Digest + '.pyz')
    if ((Get-AxiHash $Target) -ne $Digest) { throw 'Damaged program' }
    return $Target
}
function Set-AxiPointer([string]$Digest) {
    $Staging = Join-Path $HomeDir ([guid]::NewGuid().ToString() + '.tmp')
    [IO.File]::WriteAllText($Staging, $Digest)
    if (Test-Path -LiteralPath $Current) {
        [IO.File]::Replace($Staging, $Current, $Prior)
    } else {
        [IO.File]::Move($Staging, $Current)
    }
}
if ($Action -eq 'Install') {
    [IO.Directory]::CreateDirectory($HomeDir) | Out-Null
    $Path = Join-Path $HomeDir ($Version + '.pyz')
    if (-not (Test-Path -LiteralPath $Path)) {
        [IO.File]::Copy((Join-Path $PSScriptRoot 'axi.pyz'), $Path, $false)
    }
    Get-AxiProgram $Version | Out-Null
    if ((Test-Path -LiteralPath $Current) -and ([IO.File]::ReadAllText($Current) -eq $Version)) { return }
    Set-AxiPointer $Version
    return
}
if ($Action -eq 'Rollback') {
    $Old = [IO.File]::ReadAllText($Prior)
    Get-AxiProgram $Old | Out-Null
    Set-AxiPointer $Old
    return
}
$Active = [IO.File]::ReadAllText($Current)
$App = Get-AxiProgram $Active
if ($Action -eq 'Uninstall') {
    if ($Active -ne $Version) { throw 'Use the active package to uninstall' }
    Remove-Item -LiteralPath $Current
    Remove-Item -LiteralPath $App
    Write-Output 'Active program removed. Research data and prior versions retained.'
    return
}
function Invoke-AxiPython {
    & python -I $App @args
    if ($LASTEXITCODE -ne 0) { throw 'AXI command failed' }
}
Push-Location -LiteralPath $HomeDir
try {
    if ($Action -eq 'Doctor') { Invoke-AxiPython doctor }
    if ($Action -eq 'UI') { Invoke-AxiPython ui }
    if ($Action -eq 'Demo') {
        $Fixture = Join-Path $PSScriptRoot 'fixtures/settlement.json'
        $Request = Invoke-AxiPython task submit --spec $Fixture | ConvertFrom-Json
        $Receipt = Invoke-AxiPython run $Request.run_id | ConvertFrom-Json
        $Last = $Receipt.events[-1]
        if ($Last.state -ne 'COMPLETED') { throw 'Demo did not complete' }
        $Object = Join-Path $HomeDir ('.axi/objects/' + $Last.detail.artifact)
        $Value = Get-Content -LiteralPath $Object -Raw | ConvertFrom-Json
        if ($Value.total_cents -ne 150) { throw 'Unexpected settlement result' }
        Write-Output 'AXI_DEMO_OK 150'
    }
} finally {
    Pop-Location
}
