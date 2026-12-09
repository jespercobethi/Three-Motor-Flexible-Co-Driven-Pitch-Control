from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime, timezone

WORK = Path(__file__).resolve().parent
PACKAGE = Path(r'D:\三电机论文复现包_20261011')
PROJECT = Path(r'D:\Three motors journal')

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()

def write(rel,text):
    p=PACKAGE/rel;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(text,encoding='utf-8',newline='\n')

def dump(rel,value):
    write(rel,json.dumps(value,ensure_ascii=False,indent=2)+'\n')

for src,rel in [('conversation_key_points.md','本次对话关键信息.md'),
                ('portable_statistics_root.m','tools/portable_statistics.m'),
                ('input_inventory_root.md','tools/input_inventory_notes.md'),
                ('build_package.py','tools/archive_build_package.py'),
                ('finalize_package.py','tools/archive_finalize_package.py')]:
    assert (WORK/src).is_file(),src
    target=PACKAGE/rel;target.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(WORK/src,target)

state='''# 独立资料包当前状态

更新2026-10-11。当前仍在同一对话继续，用户已取消另开对话的安排。

- 论文已完成，见 `paper/manuscript/deliverables`；写作配置已确认，不再询问。
- 冻结136个MATLAB程序及现存权威run、反例/压力/测试资料已复制；旧代码未改。
- 本次对话重点见 `本次对话关键信息.md`；硕士延续建议见 `planning/masters_plan_20261010`。
- 用户目标：2027年8月完成主要工作与完整稿、2028年6月毕业；硬件/HIL资源未明确，题目与新方法尚未定案。
- 本轮只做归档和静态校验，没有MATLAB、仿真、选参、重放或bootstrap运行。
- 五个论文采用的旧run目录缺失，完整原MAT复现被阻断。四组CSV与统计MAT、两条保存重放可读取；统计入口静态审查完成，运行尚未验证。
- 后续查资料先看README、程序与数据索引、MISSING_INPUTS及PACKAGE_QA。默认 `check_package.py` 只校验文件/CSV，`paper_statistics('Check')`只预检查；`Run`才重算统计。
- 不例行运行full、resume、原N200/40阶段，也不以当前defaults的新run替换本文旧来源。

本文件是当前归档状态。`docs/original_project_state`与复制的旧接续文档是历史快照，不能据其旧命令推断当前仍需重跑。
'''
for name in ['NEXT_CHAT_CONTEXT.md','HANDOFF.md','IMPLEMENTATION_STATUS.md']:
    write(name,state)

pointer='''> 2026-10-11独立程序与证据包已整理到 `D:/三电机论文复现包_20261011`。先看包内README、MISSING_INPUTS和本次对话关键信息。复制了权威冻结代码与现存证据，没有重跑仿真或统计；完整原MAT复现仍缺五个旧run目录，新便携统计入口仅静态审查。用户现决定继续同一对话，不需要另开对话。原项目本次只更新本段接续索引，打包前接续文档已保存于独立包docs/original_project_state。

'''
updates=[]
for name in ['NEXT_CHAT_CONTEXT.md','HANDOFF.md','IMPLEMENTATION_STATUS.md']:
    original=PROJECT/name
    backup=PACKAGE/'docs/original_project_state'/name
    assert sha(original)==sha(backup),'Source changed during packaging: '+name
    old=original.read_bytes()
    original.write_bytes(pointer.encode('utf-8')+old)
    updates.append(dict(file=str(original),before_sha256=sha(backup),after_sha256=sha(original),
        modification='prepended independent package pointer; original bytes retained'))
dump('project_pointer_update.json',{'files':updates,'original_code_or_evidence_modified':False})

provenance=json.loads((PACKAGE/'copy_provenance.json').read_text(encoding='utf-8'))
origin={row['path']:row for row in provenance['files']}
excluded={'package_manifest.json','PACKAGE_QA.md','PACKAGE_VERIFY_RESULT.json','PACKAGE_TRANSPORT.json'}
files=[]
for f in sorted(PACKAGE.rglob('*')):
    if not f.is_file():continue
    rel=f.relative_to(PACKAGE).as_posix()
    if rel in excluded or rel.startswith('outputs/') or '__pycache__' in f.parts:continue
    row=dict(path=rel,bytes=f.stat().st_size,sha256=sha(f))
    if rel in origin:
        source=origin[rel]
        assert row['sha256']==source['source_sha256'],rel
        row.update(source=source['source'],role=source['role'])
    else:row['role']='new_packaging_document_or_portable_entry'
    files.append(row)
dump('package_manifest.json',dict(created_utc=datetime.now(timezone.utc).isoformat(),files=files,
    file_count=len(files),total_bytes=sum(x['bytes'] for x in files),
    exclusions=sorted(excluded)+['outputs/**','**/__pycache__/**'],
    authority_run_id='s7_reproduce_20261008_122133_202',
    code_snapshot_sha256=sha(PACKAGE/'evidence/authority_run/source_snapshot.zip'),
    original_code_and_copied_evidence_byte_preserved=True,
    verification_scope='Current copied files and snapshot; not 1486 historical consumed sources.'))
proc=subprocess.run([sys.executable,str(PACKAGE/'check_package.py')],capture_output=True,text=True,
                    encoding='utf-8',env=None)
assert proc.returncode==0,proc.stdout+'\n'+proc.stderr
result=json.loads((PACKAGE/'PACKAGE_VERIFY_RESULT.json').read_text(encoding='utf-8'))
assert result['status']=='STATIC_PACKAGE_CHECK_PASS'
write('PACKAGE_QA.md',f'''# 独立包核验记录

日期：2026-10-11；状态：STATIC_PACKAGE_CHECK_PASS。

- 清单内{len(files)}个文件，合计{sum(x['bytes'] for x in files):,}字节；逐文件大小与SHA256全部通过。
- 从权威source_snapshot.zip提取136个MATLAB文件，与code_manifest.csv及完成时同名清单一致，文件无改动；原ZIP CRC通过。
- 复制/提取的{len(origin)}项已有文件逐一匹配复制前哈希。原项目代码和证据未移动、未改写；原项目三个接续文档仅添加本包指针，其原字节有备份及哈希记录。
- 四份逐样本CSV配对结构通过：主阶段1000行/200案例/5方法；三个补充阶段各120行/40案例/3方法。方法ID、案例序、二元失败分类及主指标数值字段已检查；没有重新估计统计量。
- 本包ZIP与DOCX的CRC检查通过。两条保存重放的6个raw/config/check MAT存在且文件哈希匹配；没有重新加载或仿真。
- 新便携统计入口静态审查后保留。默认Check，显式Run才bootstrap；本轮未执行MATLAB或该统计入口，未确认重新计算结果与参考表数值一致。
- 打包前已完成稿件的MD、DOCX、图和17页最终核验材料按原字节复制，未新增论文内容或重新导出Word。旧版渲染历史保留，最终页图以`paper/manuscript/phase7_format/full_render/final_pages`为准。
- 五个采用的旧run当前缺失，因此完整原MAT复现仍是BLOCKED_MISSING_INPUTS。旧121/121、663/663、1486来源SHA是历史记录，本次核查没有重证这些原始MAT/消费来源。

机器可读报告为PACKAGE_VERIFY_RESULT.json，冻结文件清单为package_manifest.json。清单不包含自身、此说明、可重新生成的校验报告/运输报告、outputs和pycache。验证报告可重复生成；它不代表原仿真或工程验证。

打包工具脚本作为操作留痕放在tools/archive_*。它们包含当时原机器路径，目标已存在时会拒绝覆盖，不能当作迁移后的一键重新打包工具。真正便携入口为根check_package.py和paper_statistics.m。
''')

# A transport archive beside the folder, never inside the frozen tree.
archive=PACKAGE.with_suffix('.zip')
assert not archive.exists(),'Refusing to overwrite transport archive.'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
    for f in sorted(PACKAGE.rglob('*')):
        if f.is_file() and not f.relative_to(PACKAGE).as_posix().startswith('outputs/'):
            z.write(f,Path(PACKAGE.name)/f.relative_to(PACKAGE))
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    entries=len(z.infolist())
transport=dict(path=str(archive),bytes=archive.stat().st_size,sha256=sha(archive),
               zip_entries=entries,crc_check='PASS',
               note='Folder PACKAGE_TRANSPORT.json is written after archive closure and is not in the ZIP.')
dump('PACKAGE_TRANSPORT.json',transport)
print(json.dumps(dict(package=str(PACKAGE),manifest_files=len(files),copy_hashes_verified=len(origin),
      frozen_m_files=136,csv_rows=[1000,120,120,120],static_check=result['status'],
      full_original_reproduction='BLOCKED_MISSING_INPUTS',statistics_runtime_verified=False,
      archive=transport),ensure_ascii=False,indent=2))
