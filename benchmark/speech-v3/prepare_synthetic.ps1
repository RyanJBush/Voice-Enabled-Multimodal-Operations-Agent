param([Parameter(Mandatory=$true)][string]$Out)
$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath $Out) { throw 'Specify a new output directory.' }
$dir = (New-Item -ItemType Directory -Path $Out).FullName
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$protocol = Get-Content -Raw (Join-Path $PSScriptRoot 'protocol.json') | ConvertFrom-Json
try {
    $voice.SetOutputToWaveFile((Join-Path $dir 'refusal-quiet.wav'), $format)
    $voice.Speak($protocol.cases.refusal.reference)
    $voice.SetOutputToNull()
} finally { $voice.Dispose() }
Copy-Item -LiteralPath (Join-Path $PSScriptRoot '../v2/fixtures/eval-01/question.wav') -Destination (Join-Path $dir 'metric-quiet.wav')
python (Join-Path $PSScriptRoot 'add_noise.py') $dir
exit $LASTEXITCODE
