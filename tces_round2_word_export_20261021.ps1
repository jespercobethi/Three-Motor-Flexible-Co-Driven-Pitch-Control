param(
    [Parameter(Mandatory=$true)][string]$DocumentPath,
    [Parameter(Mandatory=$true)][string]$OutputDirectory
)
$ErrorActionPreference='Stop'
$taskWord=$null
$taskDoc=$null
$taskHadWord=[bool](Get-Process -Name WINWORD -ErrorAction SilentlyContinue)
$taskAlerts=$null
try {
    $taskResolved=(Resolve-Path -LiteralPath $DocumentPath).Path
    [void][System.IO.Directory]::CreateDirectory($OutputDirectory)
    $taskPdf=Join-Path $OutputDirectory 'preview.pdf'
    $taskWord=New-Object -ComObject Word.Application
    if(-not $taskHadWord){$taskWord.Visible=$false}
    $taskAlerts=$taskWord.DisplayAlerts
    $taskWord.DisplayAlerts=0
    $taskDoc=$taskWord.Documents.Open($taskResolved,$false,$true,$false)
    $taskDoc.Repaginate()
    $taskDoc.ExportAsFixedFormat($taskPdf,17)
    $taskTables=@()
    for($taskN=1;$taskN -le $taskDoc.Tables.Count;$taskN++) {
        $taskTable=$taskDoc.Tables.Item($taskN)
        $taskRows=@()
        for($taskR=1;$taskR -le $taskTable.Rows.Count;$taskR++) {
            $taskCell=$taskTable.Cell($taskR,1)
            $taskPos=$taskCell.Range.Duplicate
            $taskPos.Collapse(1)
            $taskRows += [pscustomobject]@{
                row=$taskR;page=$taskPos.Information(3)
                x_pt=$taskPos.Information(5);y_pt=$taskPos.Information(6)
            }
        }
        $taskTables += [pscustomobject]@{
            number=$taskN;rows=$taskTable.Rows.Count;columns=$taskTable.Columns.Count;positions=$taskRows
        }
    }
    $taskResult=[pscustomobject]@{
        result='EXPORTED';application='Microsoft Word';version=$taskWord.Version
        cached_page_count=$taskDoc.ComputeStatistics(2)
        cached_page_count_note='The exported PDF page count is authoritative for visual QA.'
        math_objects=$taskDoc.OMaths.Count;figures=$taskDoc.InlineShapes.Count
        table_count=$taskDoc.Tables.Count;tables=$taskTables
        opened_read_only=$true;source_saved=$false
        document_sha256=(Get-FileHash -LiteralPath $taskResolved -Algorithm SHA256).Hash.ToLower()
        pdf=$taskPdf;pdf_bytes=(Get-Item -LiteralPath $taskPdf).Length
    }
    $taskResult | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $OutputDirectory 'word_export.json') -Encoding utf8
    Write-Output ('Word '+$taskWord.Version+' exported PDF; math='+$taskDoc.OMaths.Count+'; tables='+$taskDoc.Tables.Count)
}
finally {
    if($null -ne $taskDoc){
        try {$taskDoc.Close(0)}catch{}
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($taskDoc)
    }
    if($null -ne $taskWord){
        if($null -ne $taskAlerts){try {$taskWord.DisplayAlerts=$taskAlerts}catch{}}
        if(-not $taskHadWord){try {$taskWord.Quit(0)}catch{}}
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($taskWord)
    }
}
