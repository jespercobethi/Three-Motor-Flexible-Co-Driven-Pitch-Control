from pathlib import Path
import shutil,zipfile,json,hashlib
from compress_20261019_build import ROOT
WORK=Path(__file__).resolve().parent
scripts=ROOT/'scripts';scripts.mkdir(exist_ok=True)
for p in WORK.glob('compress_20261019_*.py'):
    shutil.copy2(p,scripts/p.name)
shutil.copy2(WORK/'compress_20261019_word_qa.ps1',scripts/'compress_20261019_word_qa.ps1')
name=ROOT/'压缩全文与修改核对记录_20261019.zip'
selected=[*ROOT.glob('压缩全文_*.txt'),ROOT/'压缩与单栏图表_修改核对记录_20261019.md',
 ROOT/'content_QA.json',ROOT/'final_package_QA.json',ROOT/'cross_reference_audit.json',
 ROOT/'visual_review.json',ROOT/'task_gate_rules.xsd',ROOT/'task_gate_projection.xml',
 ROOT/'ateee_edit_manifest.json',ROOT/'drive_edit_manifest.json',ROOT/'ateee_word_layout_QA.json',ROOT/'drive_word_layout_QA.json',
 ROOT/'figures/figure_manifest.json',ROOT/'figures/automated_QA.json',*scripts.glob('*')]
with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED) as z:
    for p in selected:z.write(p,p.relative_to(ROOT).as_posix())
with zipfile.ZipFile(name,'r') as z:
    assert z.testzip() is None
files=[*ROOT.glob('*.docx'),name]
result=[{'file':str(p),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in files]
(ROOT/'delivery_files.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(result,ensure_ascii=False,indent=2))
