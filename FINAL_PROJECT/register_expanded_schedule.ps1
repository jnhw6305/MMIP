param([ValidateSet('ProtectedTemporary','UserEnvironment')][string]$CredentialMode)
$ErrorActionPreference = 'Stop'
$taskName = 'CreditGuardExpanded20261216'
$taskRoot = $PSScriptRoot
$taskOutput = Join-Path $taskRoot 'outputs\react_expanded_20261215'
$worker = Join-Path $taskRoot 'resume_expanded_job.ps1'
$psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$credentialFile = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'CreditGuardScheduledRun\GeminiExpanded20261216.bin'
$createdSecret = $false
if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) { throw 'Task already exists. No overwrite performed.' }
if (-not (Test-Path -LiteralPath $worker)) { throw 'Worker script missing' }
if (-not $CredentialMode) { throw 'An explicitly authorized credential mode is required' }
try {
    $arguments = '-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "' + $worker + '"'
    if ($CredentialMode -eq 'ProtectedTemporary') {
        if ([string]::IsNullOrWhiteSpace($env:GEMINI_API_KEY)) { throw 'Current process has no key; no task created' }
        if (Test-Path -LiteralPath $credentialFile) { throw 'Protected credential file already exists; no overwrite performed' }
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $credentialFile) | Out-Null
        Add-Type -AssemblyName System.Security
        $entropy = [Text.Encoding]::UTF8.GetBytes('CreditGuardExpanded20261216')
        $keyBytes = [Text.Encoding]::UTF8.GetBytes($env:GEMINI_API_KEY)
        $encrypted = [Security.Cryptography.ProtectedData]::Protect($keyBytes,$entropy,[Security.Cryptography.DataProtectionScope]::CurrentUser)
        [IO.File]::WriteAllBytes($credentialFile,$encrypted)
        [Array]::Clear($keyBytes,0,$keyBytes.Length)
        $createdSecret = $true
        $arguments += ' -CredentialFile "' + $credentialFile + '"'
    }
    $at = [DateTimeOffset]::Parse('2026-12-16T16:05:00+08:00').LocalDateTime
    $action = New-ScheduledTaskAction -Execute $psExe -Argument $arguments -WorkingDirectory $taskRoot
    $trigger = New-ScheduledTaskTrigger -Once -At $at
    $principal = New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
    $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 4) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Resume the frozen 75-customer ReAct/CreditGuard study once after quota reset; preserve all existing records; generate reports without changing model or billing.' | Out-Null
    $saved = Get-ScheduledTask -TaskName $taskName
    $info = Get-ScheduledTaskInfo -TaskName $taskName
    if ($saved.State -ne 'Ready') { throw 'Registered task is not ready' }
    $receipt = @{ task_name=$taskName; backend='Windows Task Scheduler'; state=[string]$saved.State; next_run=$info.NextRunTime.ToString('o'); timezone='Asia/Taipei'; credential_mode=$CredentialMode; credential_value_written_to_project=$false; temporary_key_deleted_after_attempt=($CredentialMode -eq 'ProtectedTemporary'); requires_computer_on_and_user_logged_in=$true; start_when_available=$true; worker=$worker; expected_unstarted_analyses=53; visual_review_required_after_generation=$true }
    [IO.File]::WriteAllText((Join-Path $taskOutput 'schedule_receipt.json'),($receipt | ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    Write-Output ($receipt | ConvertTo-Json)
} catch {
    if ($createdSecret -and -not (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue)) {
        if (Test-Path -LiteralPath $credentialFile) { Remove-Item -LiteralPath $credentialFile -Force }
    }
    throw
}
