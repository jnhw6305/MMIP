$ErrorActionPreference='Stop'
$taskRoot='D:\NYCU\MMIP作業\期末報告'
$buildRoot=Join-Path $taskRoot 'work\final-deck-budget-v2-20261217'
$outputRoot=Join-Path $taskRoot 'outputs\final_presentation_budget_v2_20261217'
$deckPath=Join-Path $outputRoot 'CreditGuard_期末實測成果_20261217_budget_v2_REVIEW3.pptx'
$pdfPath=Join-Path $outputRoot 'CreditGuard_期末實測成果_20261217_budget_v2_REVIEW3.pdf'
$renderRoot=Join-Path $buildRoot 'powerpoint-render'
New-Item -ItemType Directory -Path $renderRoot -Force | Out-Null
$app=New-Object -ComObject PowerPoint.Application
$app.DisplayAlerts=1
$deck=$null
$test=$null
try {
  $deck=$app.Presentations.Open($deckPath,$true,$false,$false)
  if ($deck.Slides.Count -ne 13) { throw 'Expected 13 slides' }
  $charts=0;$tables=0
  foreach ($slide in $deck.Slides) {
    foreach ($shape in $slide.Shapes) {
      if ($shape.HasChart -eq -1) { $charts++ }
      if ($shape.HasTable -eq -1) { $tables++ }
    }
  }
  if ($charts -ne 4 -or $tables -ne 12) { throw 'Expected four charts and twelve tables' }
  $deck.Export($renderRoot,'PNG',1600,900)
  $deck.SaveCopyAs($pdfPath,32)
  $copyPath=Join-Path $buildRoot 'native-edit-test.pptx'
  $deck.SaveCopyAs($copyPath,24)
  $deck.Close();$deck=$null
  $test=$app.Presentations.Open($copyPath,$false,$false,$false)
  $shape=@($test.Slides.Item(9).Shapes | Where-Object { $_.HasTable -eq -1 })[0]
  $shape.Table.Cell(1,1).Shape.TextFrame.TextRange.Text='FIRST CELL TEST'
  $shape.Table.Cell($shape.Table.Rows.Count,$shape.Table.Columns.Count).Shape.TextFrame.TextRange.Text='LAST CELL TEST'
  foreach ($slide in $test.Slides) {
    foreach ($chart in $slide.Shapes) {
      if ($chart.HasChart -eq -1) { $originalWidth=[double]$chart.Width;$chart.Width=[double]($originalWidth*.95);$chart.Width=[double]$originalWidth }
    }
  }
  $test.Save();$test.Close();$test=$null
  $test=$app.Presentations.Open($copyPath,$true,$false,$false)
  $shape=@($test.Slides.Item(9).Shapes | Where-Object { $_.HasTable -eq -1 })[0]
  if ($shape.Table.Cell(1,1).Shape.TextFrame.TextRange.Text -ne 'FIRST CELL TEST') { throw 'First edited cell did not persist' }
  if ($shape.Table.Cell($shape.Table.Rows.Count,$shape.Table.Columns.Count).Shape.TextFrame.TextRange.Text -ne 'LAST CELL TEST') { throw 'Last edited cell did not persist' }
  $test.Close();$test=$null
  $receipt=@{slide_count=13;native_charts=$charts;native_tables=$tables;opened_in_powerpoint=$true;representative_table_edits_reopened=$true;native_chart_resize_and_reopen=$true;original_deck_saved=$false;pdf=$pdfPath}
  $receipt|ConvertTo-Json|Set-Content -LiteralPath (Join-Path $buildRoot 'powerpoint_receipt.json') -Encoding utf8
  $receipt|ConvertTo-Json
} finally {
  if ($null -ne $test) { $test.Close() }
  if ($null -ne $deck) { $deck.Close() }
  $app.Quit()
  [Runtime.InteropServices.Marshal]::ReleaseComObject($app)|Out-Null
}
