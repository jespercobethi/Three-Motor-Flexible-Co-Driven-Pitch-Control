from __future__ import annotations
import hashlib
import json
import re
import shutil
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
from lxml import etree as E
from docx import Document
from tces_symbols_environment_20261021 import ROOT,OUT,SOURCE,SHA,ENV_NOTE,sha
from tces_mathtype_audit_20261021 import WORK,TARGET,NATIVE_WORK,decode_eps
from tces_round2_20261021 import canonical,prose,visible,compact


def properties(node):
    c=Counter(E.QName(e).localname for e in node.iter());shapes=[]
    for e in node.iter():
        if E.QName(e).localname!='mtable':continue
        rows=[r for r in e if E.QName(r).localname=='mtr']
        shapes.append([len(rows),[sum(E.QName(v).localname=='mtd' for v in r) for r in rows]])
    return {'subscript_slots':c['msub']+c['msubsup'],'superscript_slots':c['msup']+c['msubsup'],'table_shapes':shapes}


def main():
    assert sha(SOURCE)==SHA
    snapshot_check=ROOT/'历史计时源码对应校验.json'
    assert snapshot_check.exists()
    snapshot_records=json.loads(snapshot_check.read_text(encoding='utf-8'))
    assert len(snapshot_records)==4 and all(r['matches_historical_snapshot'] for r in snapshot_records)
    shutil.copy2(snapshot_check,ROOT/'历史计时依据/历史源码对应校验.json')
    edit=json.loads((ROOT/'符号图2与环境修改核对.json').read_text(encoding='utf-8'))
    audit=json.loads((WORK/'audit_manifest.json').read_text(encoding='utf-8'))
    render=json.loads((ROOT/'qa01/render_report.json').read_text(encoding='utf-8'))
    word=json.loads((ROOT/'qa01/word_export.json').read_text(encoding='utf-8-sig'))
    geom=json.loads((ROOT/'图2原工程/图2字体尺寸与几何核验.json').read_text(encoding='utf-8'))
    assert render['pdf_pages']==render['page_pngs']==10
    assert sha(OUT)==edit['output_sha256']==word['document_sha256']==audit['source_sha256']
    assert word['math_objects']==248 and word['figures']==6 and word['table_count']==7
    assert geom['status']=='PASS'
    assert len(audit['equations'])==20 and audit['target_verified_count']==20
    backup=Path(audit['backup_folder']);rows=[]
    for r in audit['equations']:
        n=r['number'];current=TARGET/f'{n}.eps';old=backup/f'{n}.eps'
        assert sha(current)==r['after_sha256'] and sha(old)==r['before_sha256']
        assert decode_eps(current)==(NATIVE_WORK/f'{n}.mtef').read_bytes()
        a=E.fromstring(r['mathml'].encode());b=E.fromstring((WORK/'new_readback'/f'{n}.mml').read_bytes())
        assert properties(a)==properties(b)
        assert r['readback_lexical_match'] and r['critical_structure_match']
        rows.append({'number':n,'status':'PASS','MTEF_checksum':True,'text_match':True,
                     'subscript_superscript_and_matrix_match':True,'properties':properties(b)})
    assert [r['number'] for r in audit['equations'] if r['content_change']]==[2]
    olddoc=Document(SOURCE);doc=Document(OUT)
    # Current and previous numeric table cells are unchanged. Table1 only has a symbol rename.
    assert [''.join(t._tbl.xpath('.//w:t/text()')) for t in olddoc.tables]==[''.join(t._tbl.xpath('.//w:t/text()')) for t in doc.tables]
    text_changes=[]
    for n,(a,b) in enumerate(zip(olddoc.paragraphs,doc.paragraphs),1):
        if prose(a)!=prose(b):text_changes.append(n)
    assert len(text_changes)==1 and ENV_NOTE in visible(doc)
    refs=lambda d:[canonical(p._p) for p in d.paragraphs[next(i for i,p in enumerate(d.paragraphs) if prose(p)=='参考文献'):]]
    assert refs(olddoc)==refs(doc)
    before,after=visible(olddoc),visible(doc)
    counts={'visible_before':len(compact(before)),'visible_after':len(compact(after)),
            'Han_before':len(re.findall('[\u4e00-\u9fff]',before)),'Han_after':len(re.findall('[\u4e00-\u9fff]',after))}
    counts['visible_change_percent']=100*(counts['visible_after']/counts['visible_before']-1)
    counts['Han_change_percent']=100*(counts['Han_after']/counts['Han_before']-1)
    assert abs(counts['visible_change_percent'])<2 and abs(counts['Han_change_percent'])<2
    report='''# 符号、图2、历史计时环境与MathType公式核对说明

本轮使用第二轮审阅精修稿副本，完成作者授权的三项修改，并同步检查指定MathType目录。没有重新仿真、重新整定或新增bootstrap。预览由本机Word 16.0只读导出，实际PDF共10页。

## 极对数统一

| 位置 | 处理 |
| --- | --- |
| 1.2节首次符号定义 | p改为实际数学下标形式n_p |
| 表1极对数参数行 | p改n_p，数值3不变 |
| 式(2)直轴电压项 | 极对数因子改n_p |
| 式(2)交轴电压项 | 极对数因子改n_p |
| 式(2)电磁转矩系数 | 极对数因子改n_p，3/2系数不变 |
| 1.3节名义转矩常数 | K_t,i^n=1.5 n_p ψ_i^n |

合计6处，涉及4个OMML对象。共248个原生公式对象保留，另外244个对象的XML与输入稿一致。重构用角动量p_i^n及预测标签上标p不改，模型参数和统计数值不改。

## 图2原工程

在与当前嵌入图对应的原矢量工程副本中补齐信号，保留宋体与Times New Roman，正文图仍宽7.7 cm，高度保持原值。原合并的重构、预测框拆成相邻的两个环节，以区分重构转矩和负载估计的去向。包含以下标注。

- 原始参考β_ref进入上层运动环。
- 已实现电磁输入U^{act,n}进入ESO，运动与电流测量反馈到观测环节。
- 总转矩给定U_req进入可行集与分配模块，可行总转矩U_feas反馈给参考折减。
- 负载估计M̂进入名义柔性预测，重构转矩τ̂进入预测初态。
- 上报能力I_report进入可行集，预测量进入分配模块。
- 分配指令U进入本地驱动，电压进入机电模型。

实线为前向或给定，虚线仅表示反馈；去掉了与反馈虚线语义重复的虚线分组框。SVG字号、画布和几何检查通过，未见线条穿过文字或非目标方框，已目视核对完整图和Word内实际尺寸。77 mm是本稿单栏要求，通用Nature画布宽度提醒不适用于此稿。交付保留可编辑SVG、PDF、600 dpi PNG及相对工程脚本，不冒称已生成Visio专有格式。

## 历史计时环境

作者在本轮明确确认2026年10月8日原计时使用同一台电脑及同一CPU、内存和Windows 11配置。CPU及内存当前检测与该确认相结合；进程数、软件版本和调用范围由当时保存的记录核实。worker入口、单次运行入口、指标统计与分配计时四个关键源文件均已与该历史批次保存的源码快照逐一核对哈希，内容一致。

| 项目 | 核实内容 | 依据 |
| --- | --- | --- |
| CPU | AMD Ryzen 7 8845H，8核16线程 | 机器检测及作者历史配置确认 |
| 内存 | 标称16 GB | 机器检测及作者确认 |
| 操作系统 | Windows 11 | 作者确认；当前复核快照单独保存 |
| 软件 | MATLAB 9.11.0.1769968（R2021b） | 原批次metadata及worker记录 |
| 并发 | 两个独立MATLAB后台进程，各500条任务 | 原批次metadata、启动及完成记录 |
| 预热 | 保存的worker执行路径未另设独立预热步骤 | 原worker入口与运行源码 |
| P95 | 使用单条轨迹完整求解调用序列的第95百分位，再跨200条取最大 | 原metrics.m及逐轨迹CSV |
| 计时范围 | 三变量QP有效集求解及回退判断，不含预测传播及H、g组装 | 原allocate_dynamic.m中tic/toc边界 |

表7表注已据此补齐。保留动态1.1445 ms、静态1.2868 ms，两者均为原N200记录的最大值，对应test_039。未将当前系统的具体build号回填为历史build，也没有声称排除了其他未记录的系统后台活动。该补充不改变第4.5节关于1 ms控制周期和完整嵌入式最坏执行时间仍需验证的结论。

## MathType逐式核对

指定目录的1.eps至20.eps编号齐全，均读取并校验了EPS中嵌入的MTEF数据。用本机MathType 7.8实际回读，再以当前Word中的对应公式生成更新文件；随后再次解码EPS、回读MathML，并核对正文字符、分式、根式、重音、上下标数量及矩阵行列结构，20式全部通过。

只有式(2)因本轮极对数命名发生数学符号文本变化，3个极对数因子均为n_p。其余19式数学内容与当前稿相同，更新文件同步当前换行、数字分组和花体记号的显示，不把这些排版差异认定为推导错误。式(7)、式(15)、式(16)的可行集与式(17)的摩擦项分别保持花体ℱ和普通F。

'''
    report+='| 公式号 | 编号与内容 | 上下标／矩阵 | 处理 |\n| --- | --- | --- | --- |\n'
    for r in rows:report+=f"| ({r['number']}) | 通过 | 通过 | "+('极对数更新为n_p，保留数值及式号' if r['number']==2 else '按当前稿同步输出，数学内容不变')+' |\n'
    report+='''
指定目录已经实际更新。原20份EPS保存在该目录的“修订前备份_20261021”中，未删除。新增的连续重构器没有公式号，单独放在“未编号行内公式”子目录，不命名为21，也不改变论文的1至20号公式。

EPS中的MTEF使其可由MathType继续编辑，格式背景可参见[WIRIS的MTEF说明](https://docs.wiris.com/en_US/mathtype-mtef-v5-mathtype-40-and-later)。本次结论来自本地文件校验和MathType实际回读；公式文件与当前稿一致，不等于另行证明完整柔性饱和闭环的稳定性。

## 版式与对象保护

原有样式、字体字号、页眉页脚、四个节的分栏和七张表格结构保留，23处红色上标文献标引内容和顺序不变。仅替换图2的图像内容，六幅图的原宽高和绘图XML保持不变。修改仅涉及主文档XML与图2图像部件，其余DOCX部件逐字节保持一致。全部10页已目视检查，未新增大块留白。
'''
    report+=f"\n相对本轮输入稿，可见字符变化{counts['visible_change_percent']:.2f}%，中文汉字变化{counts['Han_change_percent']:.2f}%。\n"
    report_path=ROOT/'本轮修改与公式核对说明_20261021.md';report_path.write_text(report,encoding='utf-8')
    audit['additional_readback_structure_checks']=rows
    audit['visual_equation_review']='All 20 MathType previews reviewed against manuscript; PASS.'
    (WORK/'audit_manifest.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    (TARGET/'公式核对记录_20261021.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    (TARGET/'公式核对说明_20261021.md').write_text(report,encoding='utf-8')
    # Refresh the formula package with the final human-readable audit.
    mathzip=ROOT/'MathType公式_与最新稿对应_20261021.zip'
    with ZipFile(mathzip,'w',compression=ZIP_DEFLATED) as z:
        for n in range(1,21):
            z.write(TARGET/f'{n}.eps',f'{n}.eps')
            z.write(WORK/'new_readback'/f'{n}.mml',f'MathML回读/{n}.mml')
        z.write(TARGET/'未编号行内公式/连续重构器.eps','未编号行内公式/连续重构器.eps')
        z.write(WORK/'audit_manifest.json','公式核对记录.json');z.write(report_path,'公式核对说明.md')
    figzip=ROOT/'图2可编辑原工程_20261021.zip'
    with ZipFile(figzip,'w',compression=ZIP_DEFLATED) as z:
        for p in sorted((ROOT/'图2原工程').rglob('*')):
            if not p.is_file() or '__pycache__' in p.parts:continue
            z.write(p,'图2原工程/'+p.relative_to(ROOT/'图2原工程').as_posix())
        z.write(report_path,'本轮修改与公式核对说明.md')
    # Keep all existing review records immutable, supplementing only their README.
    prior=SOURCE.parent/'复核资料_既有记录与统计脚本_20261021.zip'
    evidencezip=ROOT/'复核资料_既有指标与历史计时环境_20261021.zip'
    with ZipFile(prior) as old,ZipFile(evidencezip,'w',compression=ZIP_DEFLATED) as new:
        for name in old.namelist():
            if name=='README.md':continue
            new.writestr(name,old.read(name))
        for p in sorted((ROOT/'历史计时依据').rglob('*')):
            if p.is_file():new.write(p,'历史计时依据/'+p.relative_to(ROOT/'历史计时依据').as_posix())
        new.write(report_path,'README.md')
    scripts=ROOT/'本轮脚本';scripts.mkdir(exist_ok=True)
    for name in ('tces_symbols_environment_20261021.py','tces_mathtype_audit_20261021.py','tces_symbols_finalize_20261021.py','tces_round2_word_export_20261021.ps1','tces_round2_render_20261021.py','tces_round2_20261021.py'):
        shutil.copy2(Path(__file__).parent/name,scripts/name)
    combined=ROOT/'配套材料_图2工程_MathType与计时依据_20261021.zip'
    with ZipFile(combined,'w',compression=ZIP_DEFLATED) as z:
        for p in (mathzip,figzip,evidencezip,report_path):z.write(p,p.name)
        for p in scripts.iterdir():
            if p.is_file():z.write(p,'本轮脚本/'+p.name)
    for archive in (mathzip,figzip,evidencezip,combined):
        with ZipFile(archive) as z:assert z.testzip() is None
    final={'result':'PASS','finalized_UTC':datetime.now(timezone.utc).isoformat(),
        'source_sha256':SHA,'output_sha256':sha(OUT),'Word_PDF_pages':10,'visual_QA_pages':list(range(1,11)),
        'pole_symbol_occurrences':6,'math_objects':248,'unchanged_math_objects':244,
        'formula_number_sequence':list(range(1,21)),'MathType_numbered_files_pass':20,
        'MathType_actual_folder_updated':True,'MathType_backup_folder':str(backup),
        'MathType_content_changes':[2],'unnumbered_MathType_formula':'continuous reconstructor',
        'figure2_physical_size_cm':[7.7,7.3602944444444445],
        'figure2_geometry_status':geom['status'],'red_citations':23,'tables':7,'sections':4,
        'historical_hardware_basis':'Author confirmation plus current configuration snapshot; batch logs establish two MATLAB processes.',
        'historical_key_source_files_verified_against_archived_snapshot':4,
        'historical_CPU':'AMD Ryzen 7 8845H','memory_GB_nominal':16,'OS':'Windows 11','MATLAB':'R2021b','parallel_processes':2,
        'warmup':'No separate warm-up stage in the saved execution path.','new_simulations':0,'new_benchmarks':0,
        'counts':counts,'deliverables':[{'file':str(p),'sha256':sha(p),'bytes':p.stat().st_size} for p in (OUT,combined,mathzip,figzip,report_path)]}
    (ROOT/'最终交付核验_20261021.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'artifact.md').write_text('本轮已统一极对数n_p、补图2信号并核实历史计时环境。Word原生预览10页，公式编号1至20不变。指定MathType目录已更新且保留旧版备份。原稿作为版式依据，四个节、图片宽高和红色引文不变。没有新仿真或新计时实验。\n',encoding='utf-8')
    print(json.dumps({'result':'PASS','pages':10,'MathType_files':20,'actual_target_updated':True,
                      'counts':counts,'deliverables':final['deliverables'][:2]},ensure_ascii=False,indent=2))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8');main()
