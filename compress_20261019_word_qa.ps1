param([Parameter(Mandatory=$true)][string]$TaskRoot)
$ErrorActionPreference='Stop'
$taskWord=$null
$taskHadWord=[bool](Get-Process -Name WINWORD -ErrorAction SilentlyContinue)
try {
    $taskWord=New-Object -ComObject Word.Application
    if(-not $taskHadWord){$taskWord.Visible=$false}
    $taskAlerts=$taskWord.DisplayAlerts
    $taskWord.DisplayAlerts=0
    foreach($taskJournal in @('电工电能新技术','电气传动')) {
        $taskFile=Join-Path $TaskRoot ('三电机共驱叶片变桨协调控制仿真研究_'+$taskJournal+'_五千字紧凑单栏图表稿_20261019.docx')
        $taskDoc=$taskWord.Documents.Open($taskFile,$false,$true,$false)
        try {
            $taskDoc.Repaginate()
            $taskTables=@()
            for($taskTi=1;$taskTi -le $taskDoc.Tables.Count;$taskTi++) {
                $taskTable=$taskDoc.Tables.Item($taskTi)
                $taskCells=@()
                $taskRowPositions=@()
                for($taskRi=1;$taskRi -le $taskTable.Rows.Count;$taskRi++) {
                    for($taskCi=1;$taskCi -le $taskTable.Columns.Count;$taskCi++) {
                        $taskCell=$taskTable.Cell($taskRi,$taskCi)
                        $taskRange=$taskCell.Range.Duplicate
                        $taskRange.End=$taskRange.End-1
                        $taskLines=$taskRange.ComputeStatistics(1)
                        $taskCells += [pscustomobject]@{row=$taskRi;column=$taskCi;lines=$taskLines;text=$taskRange.Text;width_pt=$taskCell.Width}
                        if($taskCi -eq 1){
                            $taskPos=$taskCell.Range.Duplicate
                            $taskPos.Collapse(1)
                            $taskRowPositions += [pscustomobject]@{row=$taskRi;page=$taskPos.Information(3);x_pt=$taskPos.Information(5)}
                        }
                    }
                }
                $taskStart=$taskTable.Range.Duplicate
                $taskStart.Collapse(1)
                $taskEnd=$taskTable.Range.Duplicate
                $taskEnd.Collapse(0)
                $taskTables += [pscustomobject]@{number=$taskTi;start_page=$taskStart.Information(3);end_page=$taskEnd.Information(3);row_positions=$taskRowPositions;cells=$taskCells}
            }
            $taskOver=@($taskTables | ForEach-Object {$taskTn=$_.number; $_.cells | Where-Object {$_.lines -gt 2} | ForEach-Object {[pscustomobject]@{table=$taskTn;row=$_.row;column=$_.column;lines=$_.lines;text=$_.text}}})
            $taskResult=[pscustomobject]@{journal=$taskJournal;docx_sha256=(Get-FileHash -LiteralPath $taskFile -Algorithm SHA256).Hash.ToLower();math_objects=$taskDoc.OMaths.Count;figures=$taskDoc.InlineShapes.Count;tables=$taskTables;cells_over_two_lines=$taskOver;read_only=$true;saved=$false}
            $taskCode=if($taskJournal -eq '电气传动'){'drive'}else{'ateee'}
            $taskResult | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $TaskRoot ($taskCode+'_word_layout_QA.json')) -Encoding utf8
            Write-Output ($taskJournal+': cells_over_two_lines='+$taskOver.Count)
        }
        finally {$taskDoc.Close(0);[void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($taskDoc)}
    }
}
finally {
    if($null -ne $taskWord){
        try {$taskWord.DisplayAlerts=$taskAlerts}catch{}
        if(-not $taskHadWord){try {$taskWord.Quit(0)}catch{}}
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($taskWord)
    }
}
