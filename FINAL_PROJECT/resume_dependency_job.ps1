param([switch]$ValidateOnly)
$ErrorActionPreference='Stop'
$taskRoot=$PSScriptRoot
$output=Join-Path $taskRoot 'outputs\dependency_v4_20261217'
$taskName='CreditGuardDependencyV4_20261217'
$credentialFile='C:\Users\USER\Documents\Codex\credentials\CreditGuardDependencyV4_20261217.bin'
$python='C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe'
if ($ValidateOnly) {
    if (-not (Test-Path -LiteralPath $python)) { throw 'Python missing' }
    if (-not (Test-Path -LiteralPath (Join-Path $output 'frozen_manifest.json'))) { throw 'Study missing' }
    Write-Output 'Worker paths exist; no API or credential access.'
    exit 0
}
$mutex=$null
try {
    $mutex=[IO.File]::Open((Join-Path $output 'scheduled_worker.lock'),[IO.FileMode]::OpenOrCreate,[IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
    $receipt=Get-Content (Join-Path $output 'schedule_receipt.json') -Raw|ConvertFrom-Json
    $status=Get-Content (Join-Path $output 'status.json') -Raw|ConvertFrom-Json
    if ((Get-Date) -gt [DateTime]::Parse($receipt.expires) -or $status.status -eq 'complete') {
        if (Test-Path -LiteralPath $credentialFile) { Remove-Item -LiteralPath $credentialFile -Force }
        Disable-ScheduledTask -TaskName $taskName | Out-Null
        if ($status.status -eq 'complete') {
            Push-Location $taskRoot
            try { & $python dependency_v4_pipeline.py --materials-only } finally { Pop-Location }
        }
        exit 0
    }
    Add-Type -AssemblyName System.Security
    $plain=[Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($credentialFile),[Text.Encoding]::UTF8.GetBytes($taskName),[Security.Cryptography.DataProtectionScope]::CurrentUser)
    $env:GEMINI_API_KEY=[Text.Encoding]::UTF8.GetString($plain)
    [Array]::Clear($plain,0,$plain.Length)
    $env:PYTHONIOENCODING='utf-8'
    $logDir=Join-Path $output ('scheduled_logs\'+(Get-Date -Format 'yyyyMMddTHHmmss'))
    New-Item -ItemType Directory -Force -Path $logDir | Out-Null
    $proc=Start-Process -FilePath $python -ArgumentList @('dependency_v4_pipeline.py') -WorkingDirectory $taskRoot -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput (Join-Path $logDir 'stdout.log') -RedirectStandardError (Join-Path $logDir 'stderr.log')
    if ($proc.ExitCode -ne 0) { throw ('Pipeline exit '+$proc.ExitCode+'; inspect saved logs') }
    $status=Get-Content (Join-Path $output 'status.json') -Raw|ConvertFrom-Json
    if ($status.status -eq 'complete') {
        Remove-Item -LiteralPath $credentialFile -Force
        Disable-ScheduledTask -TaskName $taskName | Out-Null
    }
} catch {
    $errorReceipt=@{status='needs_attention';timestamp=(Get-Date).ToString('o');message=$_.Exception.Message}
    [IO.File]::WriteAllText((Join-Path $output 'scheduled_worker_status.json'),($errorReceipt|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    exit 1
} finally {
    $env:GEMINI_API_KEY=$null
    if ($null -ne $mutex) { $mutex.Dispose() }
}
