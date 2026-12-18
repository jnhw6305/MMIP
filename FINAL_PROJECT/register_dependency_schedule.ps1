param([switch]$ValidateOnly)
$ErrorActionPreference='Stop'
$taskRoot=$PSScriptRoot
$taskName='CreditGuardDependencyV4_20261217'
$worker=Join-Path $taskRoot 'resume_dependency_job.ps1'
$output=Join-Path $taskRoot 'outputs\dependency_v4_20261217'
$credentialFile='C:\Users\USER\Documents\Codex\credentials\CreditGuardDependencyV4_20261217.bin'
if (-not (Test-Path -LiteralPath $worker)) { throw 'Worker missing' }
if (-not (Test-Path -LiteralPath (Join-Path $output 'frozen_manifest.json'))) { throw 'Freeze study before scheduling' }
if ($ValidateOnly) { Write-Output 'Worker and frozen study exist. No key stored and no task created.'; exit 0 }
if (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue) { throw 'Task already exists; no overwrite' }
if (Test-Path -LiteralPath $credentialFile) { throw 'Credential exists; no overwrite' }
if ([string]::IsNullOrWhiteSpace($env:GEMINI_API_KEY)) { throw 'Process key unavailable' }
$created=$false
try {
    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $credentialFile) | Out-Null
    Add-Type -AssemblyName System.Security
    $plain=[Text.Encoding]::UTF8.GetBytes($env:GEMINI_API_KEY)
    $entropy=[Text.Encoding]::UTF8.GetBytes($taskName)
    $encrypted=[Security.Cryptography.ProtectedData]::Protect($plain,$entropy,[Security.Cryptography.DataProtectionScope]::CurrentUser)
    [IO.File]::WriteAllBytes($credentialFile,$encrypted)
    [Array]::Clear($plain,0,$plain.Length)
    $created=$true
    $at=(Get-Date).Date.AddHours(16).AddMinutes(5)
    if ($at -le (Get-Date)) { $at=$at.AddDays(1) }
    $expires=$at.AddDays(14)
    $psExe=Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
    $arguments='-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "'+$worker+'"'
    $action=New-ScheduledTaskAction -Execute $psExe -Argument $arguments -WorkingDirectory $taskRoot
    $trigger=New-ScheduledTaskTrigger -Daily -At $at
    $principal=New-ScheduledTaskPrincipal -UserId ([Security.Principal.WindowsIdentity]::GetCurrent().Name) -LogonType Interactive -RunLevel Limited
    $settings=New-ScheduledTaskSettingsSet -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 3) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
    Register-ScheduledTask -TaskName $taskName -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Fixed96-pair evidence-planning study; shared compiler/cache/tools/budgets. Resume saved requests after daily quota reset, no model or billing changes. Delete protected temporary key when complete or after14days; drafts require visual review.' | Out-Null
    $receipt=@{task_name=$taskName;backend='Windows Task Scheduler';next_run=(Get-ScheduledTaskInfo -TaskName $taskName).NextRunTime.ToString('o');timezone='Asia/Taipei';daily='16:05';expires=$expires.ToString('o');credential_mode='DPAPI CurrentUser encrypted temporary';key_in_project=$false;key_deleted_on_complete_or_expiry=$true;requires_power_and_logged_in_user=$true;start_when_available=$true;scheduled_executions=192;final_visual_review_required=$true}
    [IO.File]::WriteAllText((Join-Path $output 'schedule_receipt.json'),($receipt|ConvertTo-Json),[Text.UTF8Encoding]::new($false))
    Write-Output ($receipt|ConvertTo-Json)
} catch {
    if ($created -and -not (Get-ScheduledTask -TaskName $taskName -ErrorAction SilentlyContinue)) { Remove-Item -LiteralPath $credentialFile -Force }
    throw
}
