$ErrorActionPreference = 'Stop'
$taskName = 'CreditGuardExpanded20261216'
$task = Get-ScheduledTask -TaskName $taskName
$info = Get-ScheduledTaskInfo -TaskName $taskName
$credentialFile = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'CreditGuardScheduledRun\GeminiExpanded20261216.bin'
$readable = $false
$matches = $false
if (Test-Path -LiteralPath $credentialFile) {
    Add-Type -AssemblyName System.Security
    $entropy = [Text.Encoding]::UTF8.GetBytes('CreditGuardExpanded20261216')
    $plain = [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($credentialFile),$entropy,[Security.Cryptography.DataProtectionScope]::CurrentUser)
    $readable = $plain.Length -gt 0
    $matches = [Text.Encoding]::UTF8.GetString($plain) -ceq $env:GEMINI_API_KEY
    [Array]::Clear($plain,0,$plain.Length)
}
$containsKey = $false
if (-not [string]::IsNullOrWhiteSpace($env:GEMINI_API_KEY)) {
    $containsKey = @($task.Actions | Where-Object {$_.Arguments.Contains($env:GEMINI_API_KEY)}).Count -gt 0
}
@{ task_name=$taskName; state=[string]$task.State; next_run=$info.NextRunTime.ToString('o'); scheduled_user=$task.Principal.UserId; logon_type=[string]$task.Principal.LogonType; protected_credential_readable=$readable; matches_current_process_key=$matches; plaintext_key_in_task_arguments=$containsKey; requires_user_logged_in=$true } | ConvertTo-Json
