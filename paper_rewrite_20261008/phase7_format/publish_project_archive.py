"""Copy the completed writing run into the project and refresh handoff pointers.

Never overwrites a different existing archive file. Keeps byte backups of all
project handoff files before replacing their current-status front matter.
"""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import json, shutil

SRC=Path(__file__).resolve().parent.parent
PROJECT=Path('D:/Three motors journal').resolve()
DST=(PROJECT/'paper/ars_rewrite_20261009').resolve()
assert DST.is_relative_to(PROJECT/'paper') and DST!=PROJECT/'paper'
STEM='三电机共同叶片变桨协调控制论文_20261009'
def digest(p):return sha256(p.read_bytes()).hexdigest()
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

release=json.loads((SRC/'delivery_manifest.json').read_text(encoding='utf-8'))
for item in release['final_outputs']:
    p=Path(item['path'])
    assert p.is_file() and p.stat().st_size==item['bytes'] and digest(p)==item['sha256'],str(p)

files=[p for p in SRC.rglob('*') if p.is_file() and p.name not in ('project_publication_manifest.json',)]
copied=[]
for source in files:
    rel=source.relative_to(SRC);target=DST/rel;expected=digest(source)
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists():
        if digest(target)!=expected:raise RuntimeError('Refusing to overwrite a different archive file: '+str(target))
        action='already_identical'
    else:
        shutil.copy2(source,target);action='copied'
    if digest(target)!=expected:raise RuntimeError('Archive mismatch: '+str(target))
    copied.append({'relative_path':rel.as_posix(),'bytes':target.stat().st_size,'sha256':expected,'action':action})

backup=DST/'project_handoff_before_20261009';backup.mkdir(exist_ok=True)
names=['PAPER_REWRITE_HANDOFF_20261008.md','NEXT_CHAT_CONTEXT.md','HANDOFF.md','IMPLEMENTATION_STATUS.md']
old={}
for name in names:
    current=PROJECT/name;target=backup/name
    if target.exists():
        old[name]=target.read_bytes()
    else:
        old[name]=current.read_bytes();target.write_bytes(old[name])

relative='paper/ars_rewrite_20261009'
common=f'''更新：2026-10-09。论文重写与Word交付已完成，现已归档到工程目录`{relative}`。

- 完整Markdown：`{relative}/deliverables/{STEM}.md`。
- Word：`{relative}/deliverables/{STEM}.docx`。
- 含图便携包：`{relative}/论文完整交付包_20261009.zip`。
- 核验说明：`{relative}/phase7_format/DELIVERY_QA.md`；17页Word已通过既有WPS与本地Poppler逐页核验。
- 正文9516个汉字、英文摘要216词，顺序编码参考文献7条，原生公式22个、图5幅、正文表6张及附录来源表1张。

正文、图形与核验材料沿用已完成冻结结果，没有重跑仿真、选参或bootstrap；本次仅归档及更新接续文档。参考文献顺序与来源概括已核对，225项数字定位未发现数值不一致。假设、反例、记忆版与真正纯前馈的区别、阶段不合并及边际区间未校正等边界均保留。

实际源状态仍有限制：旧选参目录及四套原始主/补充run目录当前未发现。指定最终复现包的现存CSV、逐样本指标和归档代码可读取，46项写作证据副本及SHA也随本目录归档；它们不能恢复缺失的旧原始MAT。本次不声称重新核验全部旧MAT或1486个原消费来源SHA。不要例行执行旧full、resume或复现入口来填补来源缺失。

写作配置仍为已确认的简体中文约8000–10000字、英文摘要、顺序编码引用及Markdown和Word，不重复询问。未指定具体期刊，未投稿；真实电参数、机型辨识和2019全文等开放边界未关闭。没有完整ARS full证书、独立盲评或跨模型评审声明。
'''

prefixes={
 'PAPER_REWRITE_HANDOFF_20261008.md':'# 论文重写与Word交付完成\n\n'+common+'\n后续先打开以上完整稿和核验说明，再按用户具体修改要求继续。任何Word内容或版式变化之后需重新渲染核验。\n',
 'NEXT_CHAT_CONTEXT.md':'# 当前接续入口为完成稿\n\n'+common+'\n## 下一步入口\n\n先读完成稿、DELIVERY_QA.md和归档根目录publication_manifest.json。当前没有待完成的全文生成或仿真任务；不需要运行MATLAB命令。若继续文字或版式修改，以该完整稿为基底，保留证据与声明边界。\n',
 'HANDOFF.md':'# 当前交接为论文重写交付完成\n\n'+common+'\n## 可审计记录\n\n归档publication_manifest.json列源归档文件与SHA；project_handoff_before_20261009保留本次改动前四份工程交接文件的原字节。原论文初稿、重跑版及旧实验结果未覆盖。\n',
 'IMPLEMENTATION_STATUS.md':'# 当前实施状态\n\n'+common+'''\n|项目|本次实际状态|
|---|---|
|七章全文与双语摘要|已完成并交付|
|引用来源、顺序与孤立项检查|完成限定核对；7条、零孤立项|
|数值来源定位|225项；未发现数值不一致；不可核及物理来源缺口保留|
|Word与可用逐页渲染|22个原生公式、5图；WPS导出17页，全部页面核验|
|工程归档|完成稿、图件、报告、现存证据副本复制到paper/ars_rewrite_20261009|
|仿真、选参、重采样|本次未执行|
|旧原始MAT完整性复核|未执行；缺失源目录未恢复|
|期刊特定格式、投稿、实物验证|未执行，不推定完成|
'''
}

modified=[]
for name in names:
    old_text=old[name].decode('utf-8-sig')
    history='\n---\n\n## 以下为2026-10-08历史记录\n\n以下原文保留其当时状态，不表示当前稿件尚未完成，也不确认其中历史路径当前仍存在。当前写作完成状态与入口以上述2026-10-09记录为准。\n\n'
    (PROJECT/name).write_text(prefixes[name]+history+old_text,encoding='utf-8')
    modified.append({'path':str(PROJECT/name),'before_sha256':sha256(old[name]).hexdigest(),'backup':str(backup/name),'after_sha256':digest(PROJECT/name)})

old_runs=['s5r_20260930_165438_315','s6_formal_20260930_172819_449','s6_observer_pi_full_20261001_124335_395','s95_pi_lowerbound_full_20261002_141721_894','s96_pure_feedforward_full_20261007_175401_272']
manifest={'date':'2026-10-09','recorded_utc':datetime.now(timezone.utc).isoformat(),'source_archive':str(SRC),'destination_archive':str(DST),'copied_file_count':len(copied),'copied_files':copied,'source_files_byte_identical':True,'project_handoff_updates':modified,'original_source_runs_current_exists':{n:(PROJECT/'results'/n).is_dir()for n in old_runs},'final_deliverables':[{'path':str(DST/'deliverables'/(STEM+ext)),'sha256':digest(DST/'deliverables'/(STEM+ext))}for ext in('.md','.docx')],'original_paper_sources_preserved':True,'no_simulation_rerun':True,'scope_note':'Prior writing QA statements about D drive read-only refer to the writing phase. This integration adds a new archive and updates four handoff documents only; no controller, model, data or old manuscript is changed.'}
save(DST/'publication_manifest.json',manifest)
save(SRC/'phase7_format/project_publication_manifest.json',manifest)
(DST/'工程归档说明.md').write_text('# 工程归档说明\n\n本目录为已完成写作任务的字节一致归档，论文内容未再修改，原17页渲染核验适用于此处同SHA的Word。\n\n历史执行报告保留C盘当时的文件路径与原执行范围；publication_manifest.json记录本次D盘归档路径与核对SHA。写作阶段D盘只读的说明不包含其后的本轮文档归档。\n\n本轮只新增此归档及更新工程根四份交接文档。原初稿、重跑版、控制源码与实验结果没有覆盖，没有运行仿真。当前仍有旧原始run目录缺失，现存CSV副本不能代替旧原始MAT。\n',encoding='utf-8')
print(json.dumps({'archive':str(DST),'files':len(copied),'hashes_match':True,'handoff_files_updated':names,'final_deliverables':manifest['final_deliverables']},ensure_ascii=False))
