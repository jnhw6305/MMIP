param([string]$InputPath = '', [string]$OutputPath = '')
$taskOutput = Join-Path $PSScriptRoot 'outputs\react_expanded_20261215'
if (-not $InputPath) { $InputPath = Join-Path $taskOutput 'CreditGuard_Final_Report_Expanded_20261215.docx' }
if (-not $OutputPath) { $OutputPath = Join-Path $taskOutput 'CreditGuard_Final_Report_Expanded_20261215.pdf' }
$InputPath = (Resolve-Path -LiteralPath $InputPath).Path
$OutputPath = [System.IO.Path]::GetFullPath($OutputPath)
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$word.DisplayAlerts = 0
$document = $null
try {
    $document = $word.Documents.Open($InputPath, $false, $true)
    foreach ($field in $document.Fields) { $field.Update() | Out-Null }
    $document.Repaginate()
    $document.ExportAsFixedFormat($OutputPath, 17)
    Write-Output ('Pages=' + $document.ComputeStatistics(2))
    Write-Output $OutputPath
    $document.Close($false)
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($document) | Out-Null
    $document = $null
}
finally {
    if ($null -ne $document) { $document.Close($false) }
    $word.Quit()
    [System.Runtime.InteropServices.Marshal]::ReleaseComObject($word) | Out-Null
}
