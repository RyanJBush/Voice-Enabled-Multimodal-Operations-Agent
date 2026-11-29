param([switch]$RecoveryOnly)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Devices.Radios.Radio,Windows.System.Devices,ContentType=WindowsRuntime]
$null = [Windows.Devices.Radios.RadioAccessStatus,Windows.System.Devices,ContentType=WindowsRuntime]
function Await-Radio($Operation, $ResultType) {
    $method = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
    $task = $method.MakeGenericMethod($ResultType).Invoke($null, @($Operation))
    $task.Wait(); $task.Result
}
$radios = Await-Radio ([Windows.Devices.Radios.Radio]::GetRadiosAsync()) ([System.Collections.Generic.IReadOnlyList[Windows.Devices.Radios.Radio]])
$wifi = @($radios | Where-Object { $_.Kind.ToString() -eq 'WiFi' })
if ($wifi.Count -ne 1) { throw 'Expected exactly one Wi-Fi radio' }
$wifi = $wifi[0]
if ($RecoveryOnly) {
    Start-Sleep -Seconds 120
    Await-Radio ($wifi.SetStateAsync([Windows.Devices.Radios.RadioState]::On)) ([Windows.Devices.Radios.RadioAccessStatus]) | Out-Null
    exit
}
if ($wifi.State.ToString() -ne 'On') { throw 'Wi-Fi was not initially On; no changes made' }
$workspace = Split-Path $PSScriptRoot -Parent
$project = Join-Path $workspace 'outputs\project-15'
$evidence = Join-Path $project 'evidence\offline'
New-Item -ItemType Directory -Path $evidence -ErrorAction Stop | Out-Null
$python = Join-Path $workspace 'work\milestone1-venv\Scripts\python.exe'
$model = Join-Path $workspace 'work\models\faster-whisper-small'
$fixture = Join-Path $project 'benchmark\fixtures\dev-01'
$record = [ordered]@{ started=(Get-Date -Format o); radio_before=$wifi.State.ToString(); runs=@(); restored=$false }
$recovery = Start-Process powershell.exe -WindowStyle Hidden -ArgumentList @('-NoProfile', '-File', $PSCommandPath, '-RecoveryOnly') -PassThru
try {
    $access = Await-Radio ($wifi.SetStateAsync([Windows.Devices.Radios.RadioState]::Off)) ([Windows.Devices.Radios.RadioAccessStatus])
    if ($access.ToString() -ne 'Allowed') { throw "Radio change refused: $access" }
    Start-Sleep -Seconds 3
    $record.radio_during = $wifi.State.ToString()
    $record.physical_adapters_during = @(Get-NetAdapter -Physical | Select-Object Name,Status)
    if ($record.radio_during -ne 'Off' -or @(Get-NetAdapter -Physical | Where-Object Status -eq 'Up').Count -gt 0) { throw 'Physical connectivity still active' }
    foreach ($mode in @('typed', 'spoken')) {
        $cliArgs = @((Join-Path $project 'triage.py'), '--real', '--request-id', "offline-$mode", '--image', (Join-Path $fixture 'dashboard.png'))
        if ($mode -eq 'typed') { $cliArgs += @('--text', (Get-Content (Join-Path $fixture 'question.txt') -Raw)) }
        else { $cliArgs += @('--audio', (Join-Path $fixture 'question.wav'), '--speech-model-dir', $model) }
        & $python @cliArgs 1> (Join-Path $evidence "$mode.json") 2> (Join-Path $evidence "$mode.stderr.txt")
        $record.runs += @{ mode=$mode; exit_code=$LASTEXITCODE; radio_state=$wifi.State.ToString() }
    }
} catch {
    $record.error = $_.Exception.Message
} finally {
    $restoreAccess = Await-Radio ($wifi.SetStateAsync([Windows.Devices.Radios.RadioState]::On)) ([Windows.Devices.Radios.RadioAccessStatus])
    $record.restore_access = $restoreAccess.ToString()
    for ($i=0; $i -lt 20; $i++) {
        if ((Get-NetAdapter -Name 'Wi-Fi').Status -eq 'Up') { break }
        Start-Sleep -Seconds 1
    }
    $record.radio_after = $wifi.State.ToString()
    $record.wifi_adapter_after = (Get-NetAdapter -Name 'Wi-Fi').Status.ToString()
    $record.restored = $record.radio_after -eq 'On' -and $record.wifi_adapter_after -eq 'Up'
    $record.finished = Get-Date -Format o
    $record | ConvertTo-Json -Depth 6 | Set-Content (Join-Path $evidence 'network-state.json') -Encoding UTF8
    if ($record.restored) { Stop-Process -Id $recovery.Id -ErrorAction SilentlyContinue }
}
$record | ConvertTo-Json -Depth 6
if (-not $record.restored -or $record.error) { exit 1 }
