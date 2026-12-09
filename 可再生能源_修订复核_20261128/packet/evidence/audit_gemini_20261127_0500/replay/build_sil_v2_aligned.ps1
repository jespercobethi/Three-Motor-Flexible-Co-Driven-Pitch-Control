$ErrorActionPreference = 'Stop'

$compilerRoot = 'E:\matlab\sys\lcc64\lcc64'
$origC = 'E:\Three_motors_journal_recovery_20261124\restored_project\revision_20261126\c_sil\controller_sil.c'
$workDir = $PSScriptRoot
New-Item -ItemType Directory -Force -Path $workDir | Out-Null

$alignedC = Join-Path $workDir 'controller_sil_v2_aligned.c'
$diffFile = Join-Path $workDir 'controller_sil_v2_aligned.diff'

$src = [IO.File]::ReadAllText($origC)

# 1. Declare beta_g0 in controller_step_c (strict ANSI C89 declaration at block top)
$declPat = 'double innov, vg_t, vg_new, accel, vref, request;'
$declRep = 'double innov, vg_t, vg_new, beta_g0, accel, vref, request;'
if (([regex]::Matches($src, [regex]::Escape($declPat))).Count -ne 1) {
    throw 'Expected exactly one declaration line match in controller_sil.c'
}
$patched = $src.Replace($declPat, $declRep)

# 2. Align reference-governor beta_g update order to production +rev/step_dynamic_v2.m:37
$govPat = 'S->beta_g \+= P->dt \* vg_new;\r?\n\s*S->beta_g \+= P->dt \* P->gov_gain \* \(1\.0 - S->authority\) \* \(beta - S->beta_g\);'
if (([regex]::Matches($patched, $govPat)).Count -ne 1) {
    throw 'Expected exactly one governor beta_g update block in controller_sil.c'
}
$govRep = "beta_g0 = S->beta_g;`r`n    S->beta_g = beta_g0 + P->dt * vg_new + P->dt * P->gov_gain * (1.0 - S->authority) * (beta - beta_g0);"
$patched = [regex]::Replace($patched, $govPat, $govRep)

[IO.File]::WriteAllText($alignedC, $patched, (New-Object System.Text.UTF8Encoding($false)))

# Generate unified diff for audit traceability
python -c "
import difflib, pathlib
a = pathlib.Path(r'$origC').read_text(encoding='utf-8').splitlines(keepends=True)
b = pathlib.Path(r'$alignedC').read_text(encoding='utf-8').splitlines(keepends=True)
diff = list(difflib.unified_diff(a, b, fromfile='revision_20261126/c_sil/controller_sil.c', tofile='revision_v2_final_20261126/c_sil_aligned/controller_sil_v2_aligned.c', n=3))
pathlib.Path(r'$diffFile').write_text(''.join(diff), encoding='utf-8')
print(''.join(diff))
"
if ($LASTEXITCODE -ne 0) { throw 'Diff generation failed' }

# Compile and link with LCC-win64 (strict ANSI C89, matching original build flags)
$env:INCLUDE = Join-Path $compilerRoot 'include64'
$env:LIB = Join-Path $compilerRoot 'lib64'
Push-Location -LiteralPath $workDir
try {
    & "$compilerRoot\bin\lcc64.exe" "-I$env:INCLUDE" '-o' 'controller_sil_v2_aligned.obj' '-c' $alignedC
    if ($LASTEXITCODE -ne 0) { throw 'C compilation failed' }
    & "$compilerRoot\bin\lcclnk64.exe" "-L$env:LIB" '-o' 'controller_sil_v2_aligned.exe' 'controller_sil_v2_aligned.obj' 'libc64.lib' 'kernel32.lib'
    if ($LASTEXITCODE -ne 0) { throw 'C linking failed' }
} finally {
    Pop-Location
}

Write-Host '=== SHA-256 Checksums ==='
Get-FileHash -Algorithm SHA256 $origC, $alignedC, (Join-Path $workDir 'controller_sil_v2_aligned.exe') | Format-Table -AutoSize
