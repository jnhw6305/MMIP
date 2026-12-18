param([string]$CredentialFile = '', [switch]$ValidateOnly)
$ErrorActionPreference = 'Stop'
$taskRoot = $PSScriptRoot
$taskOutput = Join-Path $taskRoot 'outputs\react_expanded_20261215'
$mlPython = 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe'
$plotPython = 'D:\Python\Python313\python.exe'
$runtimeRoot = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1214-906-0_26.1214.906.0_x64__3k8sg7r9htsxt'
if (-not (Test-Path -LiteralPath (Join-Path $runtimeRoot 'dependencies\python\python.exe'))) {
    $pkg = Get-AppxPackage -Name '*CodexPrimaryRuntime*' | Sort-Object Version -Descending | Select-Object -First 1
    if ($pkg) { $runtimeRoot = $pkg.InstallLocation }
}
$docPython = Join-Path $runtimeRoot 'dependencies\python\python.exe'
$pdfRenderer = Join-Path $runtimeRoot 'dependencies\native\poppler\Library\bin\pdftoppm.exe'
$psExe = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$expectedCredential = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'CreditGuardScheduledRun\GeminiExpanded20261216.bin'

function Write-JobStatus([string]$State, [string]$Message) {
    $body = @{ status=$State; message=$Message; timestamp=(Get-Date).ToString('o'); output=$taskOutput }
    [IO.File]::WriteAllText((Join-Path $taskOutput 'scheduled_job_status.json'), ($body | ConvertTo-Json), [Text.UTF8Encoding]::new($false))
}

function Assert-Setup {
    foreach ($binary in @($mlPython,$plotPython,$docPython,$pdfRenderer)) {
        if (-not (Test-Path -LiteralPath $binary)) { throw "Required executable missing: $binary" }
    }
    foreach ($script in @('benchmark_expanded.py','expanded_outputs.py','plot_expanded.py','update_final_doc.py','render_updated_report.ps1')) {
        if (-not (Test-Path -LiteralPath (Join-Path $taskRoot $script))) { throw "Required script missing: $script" }
    }
}
if ($ValidateOnly) {
    Assert-Setup
    Push-Location $taskRoot
    try {
        & $mlPython -c "from benchmark_expanded import check_manifest; check_manifest(); print('Frozen agent/model/case checks OK')"
        if ($LASTEXITCODE -ne 0) { throw 'Frozen manifest validation failed' }
    } finally { Pop-Location }
    Write-Output 'Validation only: binaries, scripts and frozen manifest OK. No API call and no credential stored.'
    exit 0
}

$earliest = [DateTimeOffset]::Parse('2026-12-16T16:00:00+08:00')
if ([DateTimeOffset]::Now -lt $earliest) { throw 'Quota reset window has not started; no API request made.' }
$credentialOwned = $false
$logDir = Join-Path $taskOutput ('scheduled_logs\' + (Get-Date -Format 'yyyyMMddTHHmmss'))
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

function Invoke-Stage([string]$Name, [string]$Executable, [string[]]$Arguments) {
    Write-JobStatus 'running' $Name
    $stdout = Join-Path $logDir ($Name + '.stdout.log')
    $stderr = Join-Path $logDir ($Name + '.stderr.log')
    $proc = Start-Process -FilePath $Executable -ArgumentList $Arguments -WorkingDirectory $taskRoot -WindowStyle Hidden -PassThru -Wait -RedirectStandardOutput $stdout -RedirectStandardError $stderr
    if ($proc.ExitCode -ne 0) { throw "Stage $Name failed with exit code $($proc.ExitCode). Inspect stage logs; existing trials are retained." }
}

try {
    if ($CredentialFile) {
        $resolved = (Resolve-Path -LiteralPath $CredentialFile).Path
        if ($resolved -ne [IO.Path]::GetFullPath($expectedCredential)) { throw 'Unexpected protected credential path' }
        $credentialOwned = $true
        Add-Type -AssemblyName System.Security
        $entropy = [Text.Encoding]::UTF8.GetBytes('CreditGuardExpanded20261216')
        $plainBytes = [Security.Cryptography.ProtectedData]::Unprotect([IO.File]::ReadAllBytes($resolved), $entropy, [Security.Cryptography.DataProtectionScope]::CurrentUser)
        $env:GEMINI_API_KEY = [Text.Encoding]::UTF8.GetString($plainBytes)
        [Array]::Clear($plainBytes,0,$plainBytes.Length)
        # Delete the protected disk copy as soon as the process has loaded it.
        # Finally remains a fallback; no key file survives a later process timeout.
        Remove-Item -LiteralPath $resolved -Force
    } else {
        $userKey = [Environment]::GetEnvironmentVariable('GEMINI_API_KEY','User')
        if (-not [string]::IsNullOrWhiteSpace($userKey)) { $env:GEMINI_API_KEY = $userKey }
    }
    if ([string]::IsNullOrWhiteSpace($env:GEMINI_API_KEY)) { throw 'GEMINI_API_KEY unavailable. Set it in the user environment; never place it in script arguments or logs.' }
    Assert-Setup
    $env:PYTHONIOENCODING = 'utf-8'
    Invoke-Stage '01_resume' $mlPython @('benchmark_expanded.py','--run')
    $count = @(Get-ChildItem -LiteralPath (Join-Path $taskOutput 'runs') -Filter '*.json').Count
    if ($count -ne 150) { throw "Study still incomplete: $count of 150 records; no confirmatory result published." }
    Invoke-Stage '02_audit_report_data' $mlPython @('expanded_outputs.py')
    Invoke-Stage '03_figures' $plotPython @('plot_expanded.py')
    Invoke-Stage '04_word_report' $docPython @('update_final_doc.py')
    Invoke-Stage '05_pdf_report' $psExe @('-NoProfile','-ExecutionPolicy','Bypass','-File','render_updated_report.ps1')
    $renderDir = Join-Path $taskOutput 'rendered_report'
    New-Item -ItemType Directory -Force -Path $renderDir | Out-Null
    $pdfPath = Join-Path $taskOutput 'CreditGuard_Final_Report_Expanded_20261215.pdf'
    $imagePrefix = Join-Path $renderDir 'page'
    Invoke-Stage '06_render_pages' $pdfRenderer @('-png','-r','140',('"'+$pdfPath+'"'),('"'+$imagePrefix+'"'))
    Write-JobStatus 'data_and_reports_generated_pending_visual_review' 'All 150 records retained; primary statistics, figures, Word/PDF generated. Every rendered page still needs visual review before final verified delivery.'
} catch {
    Write-JobStatus 'needs_attention' $_.Exception.Message
    exit 1
} finally {
    $env:GEMINI_API_KEY = $null
    if ($credentialOwned -and (Test-Path -LiteralPath $expectedCredential)) {
        $verified = (Resolve-Path -LiteralPath $expectedCredential).Path
        if ($verified -eq [IO.Path]::GetFullPath($expectedCredential)) { Remove-Item -LiteralPath $expectedCredential -Force }
    }
}
