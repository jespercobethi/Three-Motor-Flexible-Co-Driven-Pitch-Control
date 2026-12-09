param([Parameter(Mandatory=$true)][string]$InputPath,[Parameter(Mandatory=$true)][string]$OutputPdf)
$ErrorActionPreference='Stop'
$taskDoc=$null
$taskApp=$null
$taskInput=(Resolve-Path -LiteralPath $InputPath).Path
$taskPdf=[System.IO.Path]::GetFullPath($OutputPdf)
$taskPdfDirectory=[System.IO.Path]::GetDirectoryName($taskPdf)
if(-not(Test-Path -LiteralPath $taskPdfDirectory)){New-Item -ItemType Directory -Path $taskPdfDirectory -Force|Out-Null}
try {
    $taskApp=New-Object -ComObject kwps.Application
    $taskApp.Visible=$false
    $taskApp.DisplayAlerts=0
    $taskDoc=$taskApp.Documents.Open($taskInput,$false,$true)
    try { $null=$taskDoc.Fields.Update() } catch { Write-Output 'FIELDS_UPDATE_UNAVAILABLE' }
    try { $null=$taskDoc.Repaginate() } catch { Write-Output 'REPAGINATE_UNAVAILABLE' }
    $taskExport='ExportAsFixedFormat'
    try { $taskDoc.ExportAsFixedFormat($taskPdf,17) }
    catch {
        Write-Output ('EXPORT_FIXED_FORMAT_FAILED: '+$_.Exception.Message)
        $taskExport='SaveAsPDF'
        $taskDoc.SaveAs($taskPdf,17)
    }
    if(-not(Test-Path -LiteralPath $taskPdf)){throw 'PDF was not created'}
    $taskFile=Get-Item -LiteralPath $taskPdf
    if($taskFile.Length -lt 1000){throw 'PDF is unexpectedly small'}
    [pscustomobject]@{result='EXPORTED';method=$taskExport;bytes=$taskFile.Length;path=$taskFile.FullName}|ConvertTo-Json -Compress
}
finally {
    if($null -ne $taskDoc){try{$taskDoc.Close(0)}catch{};[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($taskDoc)}
    if($null -ne $taskApp){try{$taskApp.Quit(0)}catch{};[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($taskApp)}
}
