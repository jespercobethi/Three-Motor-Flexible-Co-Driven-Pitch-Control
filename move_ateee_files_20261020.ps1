$ErrorActionPreference = 'Stop'
$planPath = 'C:\Users\xuan1\Documents\ChatGPT\三电机驱动\ateee_transfer_plan_20261020.json'
$plan = Get-Content -LiteralPath $planPath -Raw -Encoding utf8 | ConvertFrom-Json
$targetRoot = (Resolve-Path -LiteralPath $plan.target).ProviderPath.TrimEnd('\')
$expectedTarget = 'D:\Three motors journal\paper\template_format_20261013\电工电能新技术模板'
if (-not $targetRoot.Equals($expectedTarget, [StringComparison]::OrdinalIgnoreCase)) { throw 'Unexpected destination root' }
$sourceRoots = @($plan.allowed_source_roots | ForEach-Object { (Resolve-Path -LiteralPath $_).ProviderPath.TrimEnd('\') })

function Is-Within([string]$Candidate, [string]$Directory) {
    return $Candidate.StartsWith($Directory.TrimEnd('\') + '\', [StringComparison]::OrdinalIgnoreCase)
}

# Check every resolved absolute file before mutating anything.
foreach ($entry in $plan.entries) {
    $sourcePath = (Resolve-Path -LiteralPath $entry.source).ProviderPath
    $destPath = [IO.Path]::GetFullPath($entry.destination)
    if (-not (@($sourceRoots | Where-Object { Is-Within $sourcePath $_ }).Count -ge 1)) { throw "Source outside project: $sourcePath" }
    if (Is-Within $sourcePath $targetRoot) { throw "Source already within target: $sourcePath" }
    if (-not (Is-Within $destPath $targetRoot)) { throw "Destination outside target: $destPath" }
    $fileItem = Get-Item -LiteralPath $sourcePath -Force
    if ($fileItem.PSIsContainer) { throw "Expected individual file: $sourcePath" }
    if (($fileItem.Attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw "Reparse point requires separate handling: $sourcePath" }
    if (Test-Path -LiteralPath $destPath) { throw "Destination exists: $destPath" }
    $digest = (Get-FileHash -LiteralPath $sourcePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($digest -ne $entry.sha256) { throw "Source changed after inventory: $sourcePath" }
}

$logPath = Join-Path $targetRoot '转移执行日志_20261020.jsonl'
if (Test-Path -LiteralPath $logPath) { throw 'Existing transfer log; inspect before retrying' }
$done = [System.Collections.Generic.List[object]]::new()
foreach ($entry in $plan.entries) {
    $sourcePath = (Resolve-Path -LiteralPath $entry.source).ProviderPath
    $destPath = [IO.Path]::GetFullPath($entry.destination)
    if (-not (Is-Within $destPath $targetRoot)) { throw 'Destination boundary changed' }
    $destDirectory = [IO.Path]::GetDirectoryName($destPath)
    if (-not (Test-Path -LiteralPath $destDirectory)) { New-Item -ItemType Directory -Path $destDirectory -Force | Out-Null }
    if ($entry.action -eq 'move') {
        Move-Item -LiteralPath $sourcePath -Destination $destPath -ErrorAction Stop
    } elseif ($entry.action -eq 'copy') {
        Copy-Item -LiteralPath $sourcePath -Destination $destPath -ErrorAction Stop
    } else { throw 'Unknown action' }
    $digest = (Get-FileHash -LiteralPath $destPath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($digest -ne $entry.sha256) { throw "Target hash mismatch: $destPath" }
    if ($entry.action -eq 'move' -and (Test-Path -LiteralPath $sourcePath)) { throw "Move source still exists: $sourcePath" }
    $record = [pscustomobject]@{ source=$sourcePath; destination=$destPath; action=$entry.action; sha256=$digest; verified=$true }
    $record | ConvertTo-Json -Compress | Add-Content -LiteralPath $logPath -Encoding utf8
    $done.Add($record)
}
$plan | ConvertTo-Json -Depth 10 | Set-Content -LiteralPath (Join-Path $targetRoot '新旧路径与哈希清单_20261020.json') -Encoding utf8
[pscustomobject]@{
    verified_files=$done.Count
    moved=@($done | Where-Object { $_.action -eq 'move' }).Count
    copied_shared=@($done | Where-Object { $_.action -eq 'copy' }).Count
    destination=$targetRoot
} | ConvertTo-Json -Compress
