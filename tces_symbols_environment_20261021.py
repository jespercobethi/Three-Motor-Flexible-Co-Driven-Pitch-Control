from __future__ import annotations
import hashlib
import json
import re
import shutil
import sys
from copy import deepcopy
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from datetime import datetime,timezone
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import RGBColor
from lxml import etree
from tces_round2_20261021 import canonical,replace,prose

BASE=Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版')
SOURCE=BASE/'第二轮审阅意见精修_20261021/三电机共驱叶片变桨协调控制仿真研究_电工技术学报_第二轮审阅精修稿_20261021.docx'
ROOT=BASE/'符号图2与计时环境闭合_20261021'
OUT=ROOT/'三电机共驱叶片变桨协调控制仿真研究_电工技术学报_符号图2与计时环境闭合稿_20261021.docx'
FIGURE=ROOT/'图2原工程/图2_信号标注.png'
BATCH=Path(r'D:/Three motors journal/results/s6_formal_20261008_153032_765/batch_paired_20261008_153038_214')
SHA='0417d762713662e311b6bd0f9ac178f325ee5f5a9a624650ba561123d95ef1d8'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def xp(n,path):return etree.XPath(path,namespaces=NS)(n)


def symbol_np(original_run):
    result=OxmlElement('m:sSub')
    base=OxmlElement('m:e');r=deepcopy(original_run);r.find(qn('m:t')).text='n';base.append(r);result.append(base)
    sub=OxmlElement('m:sub');r=deepcopy(original_run);r.find(qn('m:t')).text='p'
    pr=r.find(qn('m:rPr'))
    if pr is None:pr=OxmlElement('m:rPr');r.insert(0,pr)
    sty=pr.find(qn('m:sty'))
    if sty is None:sty=OxmlElement('m:sty');pr.append(sty)
    sty.set(qn('m:val'),'p');sub.append(r);result.append(sub)
    return result


ENV_NOTE='注：电流峰值跨200条取最大，积分取均值。计时平台为AMD Ryzen 7 8845H（8核16线程）、16 GB内存、Windows 11与MATLAB R2021b；两个独立后台进程并发，未单独预热。计时含三变量QP有效集求解及回退判断，不含预测传播和目标函数组装。每条轨迹按完整调用序列取P95，表内取200条P95的最大值。“—”表示未单独采集代数投影计时。'


def prepare_history():
    out=ROOT/'历史计时依据';out.mkdir(exist_ok=True)
    files=['metadata.json','worker_01_launch.ps1','worker_02_launch.ps1','worker_01_STARTED.txt',
           'worker_02_STARTED.txt','worker_01_DONE.txt','worker_02_DONE.txt','worker_01.log','worker_02.log']
    records=[]
    for filename in files:
        src=BATCH/filename;dst=out/filename;shutil.copy2(src,dst)
        records.append({'file':filename,'source':str(src),'sha256':sha(src),'bytes':src.stat().st_size})
    metadata=json.loads((out/'metadata.json').read_text(encoding='utf-8-sig'))
    assert metadata['workers']==2 and metadata['task_count']==1000
    assert metadata['serial_fallback_workers']==[]
    code=BASE/'闭环稿独立审阅_20261020/packet/experiments/N200/code'
    for rel in ['run_study_worker.m','source/+study/run_one.m','source/+coord/metrics.m','source/+coord/allocate_dynamic.m']:
        src=code/rel;dst=out/'source'/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
        records.append({'file':str(dst.relative_to(out)),'source':str(src),'sha256':sha(src),'bytes':src.stat().st_size})
    worker=(code/'run_study_worker.m').read_text(encoding='utf-8')
    metric=(code/'source/+coord/metrics.m').read_text(encoding='utf-8')
    assert 'study.run_one' in worker and 'times=sort([d.solve_seconds]*1e3)' in metric
    current_snapshot=ROOT/'当前机器配置_复核快照.json'
    assert current_snapshot.exists()
    hardware=json.loads(current_snapshot.read_text(encoding='utf-8-sig'))
    confirmation={
        'confirmed_by':'human author in this chat','confirmation_date':'2026-10-21',
        'historical_run_date':'2026-10-08',
        'question':'原计时是否使用当前AMD Ryzen 7 8845H、16 GB内存、Windows 11电脑及相同配置',
        'answer':'确认，当时也是这台电脑和上述配置',
        'historical_CPU':'AMD Ryzen 7 8845H','CPU_cores':8,'CPU_logical_processors':16,
        'historical_memory':'16 GB nominal installed memory','historical_OS':'Windows 11',
        'OS_build_boundary':'当前复核检测的build不作为2026-10-08的历史build回填。',
        'MATLAB':'9.11.0.1769968 (R2021b), saved batch record',
        'actual_concurrency':'two independent background MATLAB processes, 500 assigned tasks each',
        'warmup':'No dedicated warm-up stage in the saved worker execution path.',
        'P95_scope':'All saved per-trajectory solve_seconds calls; no first-call exclusion.',
        'measurement_boundary':'QP core plus feasible-fallback judgment; prediction and H/g construction excluded.',
        'source_records':records,'captured_hardware_snapshot':hardware,
        'new_simulations':0,'new_benchmarks':0}
    (out/'硬件确认与计时口径.json').write_text(json.dumps(confirmation,ensure_ascii=False,indent=2),encoding='utf-8')
    return confirmation


def build():
    ROOT.mkdir(exist_ok=True);assert sha(SOURCE)==SHA;assert FIGURE.is_file()
    history=prepare_history()
    d=Document(SOURCE);old=Document(SOURCE)
    groups=[('正文极对数定义',d.paragraphs[28],1),('式(2)',d.paragraphs[29],3),
            ('名义转矩常数定义',d.paragraphs[41],1),('表1极对数参数行',d.tables[0].cell(1,0).paragraphs[0],1)]
    before=[canonical(e) for e in d._element.xpath('.//m:oMath')]
    edits=[];reversible=[]
    all_math=d._element.xpath('.//m:oMath')
    for label,p,expected in groups:
        assert label!='表1极对数参数行' or prose(p).startswith('极对数')
        matches=[r for r in p._p.xpath('.//m:r') if xp(r,'./m:t/text()')==['p']]
        assert len(matches)==expected,(label,len(matches))
        for r in matches:
            owner=xp(r,'ancestor::m:oMath')[0];idx=all_math.index(owner)
            item=symbol_np(r);parent=r.getparent();parent.replace(r,item)
            reversible.append((parent,item,deepcopy(r)))
            edits.append({'location':label,'math_object_index_1based':idx+1,'from':'p','to':'n_p','meaning':'极对数'})
    assert len(edits)==6
    changed_math=sorted({e['math_object_index_1based'] for e in edits})
    assert len(changed_math)==4
    changed_after=[canonical(e) for e in d._element.xpath('.//m:oMath')]
    for parent,item,r in reversible:parent.replace(item,r)
    assert [canonical(e) for e in d._element.xpath('.//m:oMath')]==before
    # Reapply the already-verified local substitutions.
    for parent,item,r in reversible:
        target=next(x for x in parent if canonical(x)==canonical(r));parent.replace(target,item)
    assert [canonical(e) for e in d._element.xpath('.//m:oMath')]==changed_after
    note=next(p for p in d.paragraphs if prose(p).startswith('注：两列电流峰值跨200条取最大'))
    oldnote=prose(note);replace(note,oldnote,ENV_NOTE)
    image_part=d.part.related_parts[d.inline_shapes[1]._inline.graphic.graphicData.pic.blipFill.blip.embed]
    image_name=str(image_part.partname).lstrip('/')
    with ZipFile(SOURCE) as archive,ZipFile(OUT,'w') as result:
        for info in archive.infolist():
            data=archive.read(info.filename)
            if info.filename=='word/document.xml':data=etree.tostring(d._element,encoding='UTF-8',xml_declaration=True,standalone=True)
            elif info.filename==image_name:data=FIGURE.read_bytes()
            result.writestr(info,data)
    result=Document(OUT);checks=[]
    def check(key,ok,detail=None):
        checks.append({'check':key,'passed':bool(ok),'details':detail});assert ok,(key,detail)
    check('source_unchanged',sha(SOURCE)==SHA)
    current=result._element.xpath('.//m:oMath')
    check('248_math_objects_preserved',len(current)==len(before)==248)
    actual=[i+1 for i,(a,b) in enumerate(zip(before,current)) if a!=canonical(b)]
    check('only_four_authorized_objects_change',actual==changed_math,actual)
    check('six_pole_pair_symbols',len(edits)==6)
    check('all_other_244_math_XML_identical',all(a==canonical(b) for i,(a,b) in enumerate(zip(before,current),1) if i not in changed_math))
    check('sections_and_page_geometry_identical',[canonical(s._sectPr) for s in old.sections]==[canonical(s._sectPr) for s in result.sections])
    check('all_six_drawing_XML_and_sizes_identical',[canonical(x) for x in old._element.xpath('.//w:drawing')]==[canonical(x) for x in result._element.xpath('.//w:drawing')])
    check('seven_table_grids_identical',len(result.tables)==len(old.tables)==7 and all(canonical(a._tbl.tblPr)==canonical(b._tbl.tblPr) and canonical(a._tbl.tblGrid)==canonical(b._tbl.tblGrid) for a,b in zip(old.tables,result.tables)))
    checks_citations=[]
    for doc in (old,result):
        calls=[]
        for p in doc.paragraphs:
            if prose(p)=='参考文献':break
            for r in p.runs:
                if re.fullmatch(r'\[\d+(?:[,，]\d+)*\]',r.text):calls.append((r.text,r.font.color.rgb==RGBColor(255,0,0),r.font.superscript))
        checks_citations.append(calls)
    check('all_23_red_citations_identical',checks_citations[0]==checks_citations[1] and len(checks_citations[1])==23)
    with ZipFile(SOURCE) as a,ZipFile(OUT) as b:
        changed_parts=[n for n in a.namelist() if a.read(n)!=b.read(n)]
        check('only_main_XML_and_figure2_part_changed',sorted(changed_parts)==sorted(['word/document.xml',image_name]),changed_parts)
    record={'source':str(SOURCE),'source_sha256':SHA,'output':str(OUT),'output_sha256':sha(OUT),
        'pole_symbol_changes':edits,'historical_environment':history,'table7_note_before':oldnote,'table7_note_after':ENV_NOTE,
        'figure2_image_part':image_name,'figure2_png_sha256':sha(FIGURE),'checks':checks,
        'new_simulations':0,'new_statistics':0}
    (ROOT/'符号图2与环境修改核对.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    inputs=ROOT/'inputs';inputs.mkdir(exist_ok=True);shutil.copy2(SOURCE,inputs/SOURCE.name)
    print(json.dumps({'output':str(OUT),'math_objects':248,'changed_math_objects':changed_math,'pole_occurrences':6,'history_workers':2,'image_part':image_name},ensure_ascii=False,indent=2))


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    build()
