"""Assemble the final manuscript folder and a portable reproduction package."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shutil
from zipfile import ZipFile

WORK=Path(__file__).resolve().parent
BASE=Path('D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版')
PREVIOUS=BASE/'符号图2与计时环境闭合_20261021'
ROOT=BASE/'终稿'
PROG=ROOT/'复现程序'
DOC=PROG/'文稿与图件'
SOURCE=PREVIOUS/'三电机共驱叶片变桨协调控制仿真研究_电工技术学报_符号图2与计时环境闭合稿_20261021.docx'
PACKET=BASE/'闭环稿独立审阅_20261020/packet/experiments'
FIG1='图1_三电机共驱变桨柔性传动结构'


def copy(src,dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,dst)
    # Copies of read-only evidence must remain runnable/editable in the new package.
    dst.chmod(dst.stat().st_mode | 0o200)


def prepare():
    DOC.mkdir(parents=True,exist_ok=True)
    for name in ('draw_fig1.py','rebuild_docx.py'):
        copy(WORK/'tces_final_programs'/name,DOC/name)
    for name in ('verify_results.py','replay_frozen.m'):
        copy(WORK/'tces_final_programs'/name,PROG/name)
    copy(SOURCE,DOC/'inputs/修改前文稿.docx')
    copy(Path('C:/Users/xuan1/Downloads/图1修改说明.md'),DOC/'inputs/图1修改说明.md')
    copy(WORK/'tces_round2_word_export_20261021.ps1',DOC/'export_word_pdf.ps1')
    copy(WORK/'tces_round2_render_20261021.py',ROOT/'核验记录/本轮渲染脚本_来源副本.py')
    for folder in ['图2原工程','历史计时依据']:
        target=ROOT/('图件原工程/图2' if folder=='图2原工程' else folder)
        for file in (PREVIOUS/folder).rglob('*'):
            if file.is_file() and '__pycache__' not in file.parts:
                copy(file,target/file.relative_to(PREVIOUS/folder))
    equations=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/MathType公式_20261014')
    for n in range(1,21):
        copy(equations/f'{n}.eps',ROOT/'MathType公式'/f'{n}.eps')
    for file in (equations/'未编号行内公式').glob('*.eps'):
        copy(file,ROOT/'MathType公式/未编号行内公式'/file.name)
    for name in ('公式核对记录_20261021.json','公式核对说明_20261021.md'):
        copy(equations/name,ROOT/'MathType公式'/name)
    inventory=json.loads((PACKET/'inventory.json').read_text(encoding='utf-8'))
    provenance=[]
    for item in inventory:
        label=item['label'];old=PACKET/label;new=PROG/'MATLAB'/label
        for file in old.rglob('*'):
            if file.is_file() and '__pycache__' not in file.parts:
                copy(file,new/file.relative_to(old))
        raw=Path(item['original_directory'])
        jobs=[p for p in raw.glob('*/jobs.mat') if ('confirmation' in p.parent.name or 'batch_paired_' in p.parent.name)]
        assert len(jobs)==1,(label,jobs)
        copy(jobs[0],new/'confirmation_jobs.mat')
        provenance.append({'experiment':label,'saved_bundle_sha256':hashlib.sha256(jobs[0].read_bytes()).hexdigest(),
                           'frozen_config_source':jobs[0].parent.name,'paired_cohort_included':True})
    (PROG/'冻结配置来源.json').write_text(json.dumps(provenance,ensure_ascii=False,indent=2),encoding='utf-8')
    (PROG/'requirements.txt').write_text('python-docx==1.2.0\nlxml==6.1.1\nreportlab==4.4.9\nPillow==12.3.0\npypdf==6.10.0\npdfplumber==0.11.9\n',encoding='utf-8')
    (PROG/'一键复现.ps1').write_text(r'''param([string]$PythonPath='',[string]$OutputDirectory='')
$ErrorActionPreference='Stop'
$taskRoot=$PSScriptRoot
if(-not $PythonPath){
    $taskBundled=Join-Path $env:USERPROFILE '.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe'
    if(Test-Path -LiteralPath $taskBundled){$PythonPath=$taskBundled}else{$PythonPath='python'}
}
if(-not $OutputDirectory){$OutputDirectory=Join-Path $taskRoot ('output\rebuild_'+(Get-Date -Format 'yyyyMMdd_HHmmss'))}
if(Test-Path -LiteralPath $OutputDirectory){throw 'Use a new output folder; existing files will not be overwritten.'}
[void][IO.Directory]::CreateDirectory($OutputDirectory)
& $PythonPath (Join-Path $taskRoot '文稿与图件\draw_fig1.py') --out (Join-Path $OutputDirectory '图1')
if($LASTEXITCODE -ne 0){throw 'Figure rebuild failed.'}
& $PythonPath (Join-Path $taskRoot '文稿与图件\rebuild_docx.py') --figure (Join-Path $OutputDirectory '图1\图1_三电机共驱变桨柔性传动结构.png') --out (Join-Path $OutputDirectory '论文重建.docx')
if($LASTEXITCODE -ne 0){throw 'Manuscript rebuild failed.'}
& $PythonPath (Join-Path $taskRoot 'verify_results.py') --out (Join-Path $OutputDirectory '统计复核.json')
if($LASTEXITCODE -ne 0){throw 'Frozen statistics check failed.'}
Write-Output ('PASS: '+$OutputDirectory)
''',encoding='utf-8-sig')
    (ROOT/'artifact.md').write_text('Final TCES manuscript. Retain the verified source template and all column geometry. Figure 1 remains 77 mm wide at its original height. Change five authorized paragraphs only; protect 248 OMML objects, red citations, all seven tables and the other five image parts. Render with native Word read-only export plus Poppler and inspect all pages.\n',encoding='utf-8')
    print(json.dumps({'root':str(ROOT),'portable_experiments':len(provenance)},ensure_ascii=False))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    prepare()
