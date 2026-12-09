from pathlib import Path
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile

root=Path(r'D:\三电机论文复现包_20261011').resolve()
archive=root.with_suffix('.zip')
staging=archive.with_name(archive.name+'.cache-cleanup-staging')
removed='paper/manuscript/phase7_format/__pycache__/omml_math.cpython-312.pyc'
removed_sha='c88823a1ee7d3c1fe514fac85968d647b5c6754ef1d78d71478a1ce6bc6fda4e'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def dump(name,obj):
    (root/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

assert not (root/removed).exists(), 'Cache removal did not finish.'
assert not (root/removed).parent.exists(), 'Empty cache directory was not removed.'
before=json.loads((root/'package_manifest.json').read_text(encoding='utf-8'))
# Existing scientific/source/document payloads must still match the prior manifest.
for item in before['files']:
    assert (root/item['path']).is_file(), item['path']
    assert sha(root/item['path'])==item['sha256'], item['path']
source=root/'paper/manuscript/phase7_format/omml_math.py'
assert source.is_file()
provenance=json.loads((root/'copy_provenance.json').read_text(encoding='utf-8'))
matches=[r for r in provenance['files'] if r['path']==removed]
assert len(matches)==1 and matches[0]['source_sha256']==removed_sha
matches[0]['retention_status']='removed_regenerable_python_bytecode_cache_20261011'
provenance['cleanup_events']=[dict(date='2026-10-11',removed_path=removed,
    removed_bytes=16455,removed_sha256=removed_sha,source_preserved=True)]
provenance['retained_copied_or_extracted_files']=636
dump('copy_provenance.json',provenance)
dump('CACHE_CLEANUP.json',dict(date='2026-10-11',scope=str(root),removed_files=[dict(
    path=removed,bytes=16455,sha256=removed_sha,reason='Regenerable CPython bytecode; omml_math.py retained')],
    removed_empty_directory='paper/manuscript/phase7_format/__pycache__',
    source_file='paper/manuscript/phase7_format/omml_math.py',source_sha256=sha(source),
    original_project_or_archive_modified=False,matlab_executed=False,simulation_executed=False,
    bootstrap_executed=False,old_transport_sha256=sha(archive),transport_rebuild_required=True))

readme=root/'README.md'
readme.write_text(readme.read_text(encoding='utf-8')+'''\n## 缓存清理记录

2026-10-11按用户要求删除写作脚本的1个CPython字节码缓存（16,455字节）及其空`__pycache__`目录，保留对应`omml_math.py`源文件。清理范围为这个独立包及其同名ZIP；原工程/原归档未清理。清单和ZIP已同步更新，源码、数据、论文、日志及来源核验材料保持原样。缓存可由Python重新生成，记录见CACHE_CLEANUP.json。
''',encoding='utf-8')

excluded={'package_manifest.json','PACKAGE_QA.md','PACKAGE_VERIFY_RESULT.json','PACKAGE_TRANSPORT.json'}
rows=[]
old_rows={r['path']:r for r in before['files']}
for p in sorted(root.rglob('*')):
    if not p.is_file():continue
    rel=p.relative_to(root).as_posix()
    if rel in excluded or rel.startswith('outputs/') or '__pycache__' in p.parts:continue
    row=dict(path=rel,bytes=p.stat().st_size,sha256=sha(p))
    old=old_rows.get(rel)
    if old:
        row.update({k:v for k,v in old.items() if k not in {'path','bytes','sha256'}})
    else:row['role']='cache_cleanup_audit_record'
    rows.append(row)
before.update(files=rows,file_count=len(rows),total_bytes=sum(r['bytes'] for r in rows),
              cache_cleanup_date='2026-10-11',cache_files_removed=1,
              retained_original_copies=636)
dump('package_manifest.json',before)
proc=subprocess.run([sys.executable,str(root/'check_package.py')],capture_output=True,text=True,encoding='utf-8')
assert proc.returncode==0,proc.stdout+'\n'+proc.stderr
report=json.loads((root/'PACKAGE_VERIFY_RESULT.json').read_text(encoding='utf-8'))
assert report['status']=='STATIC_PACKAGE_CHECK_PASS'
qa=root/'PACKAGE_QA.md'
text=qa.read_text(encoding='utf-8')
text=re.sub(r'清单内\d+个文件，合计[\d,]+字节',f'清单内{len(rows)}个文件，合计{sum(r["bytes"] for r in rows):,}字节',text)
text=text.replace('复制/提取的637项已有文件逐一匹配复制前哈希。',
    '打包时637项复制/提取文件匹配原哈希；缓存清理后保留636项，1项可再生成字节码缓存已删除。')
text+='''\n2026-10-11缓存清理后再次校验通过：删除1个pyc及空缓存目录，保留Python源文件；清单和同名ZIP同步更新。9项静态检查通过，未重跑MATLAB、仿真或统计。删除记录及旧ZIP的哈希保留在CACHE_CLEANUP.json。\n'''
qa.write_text(text,encoding='utf-8')

assert not staging.exists(), 'Staging archive already exists; do not overwrite.'
with zipfile.ZipFile(staging,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for p in sorted(root.rglob('*')):
        if not p.is_file():continue
        rel=p.relative_to(root).as_posix()
        if rel=='PACKAGE_TRANSPORT.json' or rel.startswith('outputs/') or '__pycache__' in p.parts or p.suffix in {'.pyc','.pyo'}:continue
        z.write(p,Path(root.name)/p.relative_to(root))
with zipfile.ZipFile(staging) as z:
    assert z.testzip() is None
    assert not any('__pycache__' in p or p.endswith(('.pyc','.pyo')) for p in z.namelist())
    entries=len(z.infolist())
# One explicit, verified ZIP is atomically replaced by its checked clean version.
assert archive.parent==root.parent and staging.parent==root.parent
os.replace(staging,archive)
dump('PACKAGE_TRANSPORT.json',dict(path=str(archive),bytes=archive.stat().st_size,
    sha256=sha(archive),zip_entries=entries,crc_check='PASS',cache_entries=0,
    note='Transport report is regenerated after ZIP closure and is excluded from the ZIP.'))
remaining=[str(p.relative_to(root)) for p in root.rglob('*') if
    (p.is_dir() and p.name=='__pycache__') or (p.is_file() and p.suffix in {'.pyc','.pyo'})]
assert not remaining,remaining
print(json.dumps(dict(deleted_cache_files=1,freed_folder_bytes=16455,remaining_cache_files=0,
    manifest_files=len(rows),static_checks=f'{sum(r["pass_check"] for r in report["checks"])}/{len(report["checks"])}',
    zip_crc='PASS',zip_cache_entries=0,zip_bytes=archive.stat().st_size),ensure_ascii=False))
