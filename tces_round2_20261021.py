"""Apply the author's second-round plan to a COPY, preserving original OOXML objects."""
from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import statistics
import sys
from collections import Counter
from copy import deepcopy
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from lxml import etree

sys.stdout.reconfigure(encoding='utf-8')
BASE=Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版')
SOURCE=BASE/'正文恢复稿闭环修正_20261020/三电机共驱叶片变桨协调控制仿真研究_电工技术学报_闭环文字修正稿_20261020.docx'
PACKET=BASE/'闭环稿独立审阅_20261020/packet'
ROOT=BASE/'第二轮审阅意见精修_20261021'
OUT=ROOT/'三电机共驱叶片变桨协调控制仿真研究_电工技术学报_第二轮审阅精修稿_20261021.docx'
GUIDE=Path(r'C:/Users/xuan1/Downloads/GPT修改意见_闭环文字修正稿_依据第二轮审阅.md')
NUMBERED=Path(r'C:/Users/xuan1/Downloads/稿件编号文本_电工技术学报闭环文字修正稿_20261020.txt')
SOURCE_SHA='15362ebaccf4d56086556bdf3206c43ecdd7085111aa72d82c14b749a3c4a5f7'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'm':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
CITE=re.compile(r'\[\d+(?:[,，]\d+)*\]')
DATASETS={
    'N200':Path(r'D:/Three motors journal/results/s6_formal_20261008_153032_765'),
    'PI40':Path(r'D:/Three motors journal/results/s6_observer_pi_full_20261008_171009_307'),
    'PI_low_grid':Path(r'D:/Three motors journal/results/s95_pi_lowerbound_full_20261008_174230_216'),
    'pureFF40':Path(r'D:/Three motors journal/results/s96_pure_feedforward_full_20261008_180609_532')}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(e):return b'' if e is None else etree.tostring(e,method='c14n',exclusive=True)
def prose(p):return ''.join(p._p.xpath('.//w:t/text()'))
def compact(s):return re.sub(r'\s+','',s)
def visible(doc):
    parts=[]
    for elem in doc._element.body:
        if elem.tag==qn('w:tbl'):
            for row in elem.findall(qn('w:tr')):
                parts.append('\t'.join(''.join(cell.xpath('.//w:t/text()')) for cell in row.findall(qn('w:tc'))))
        else:parts.append(''.join(elem.xpath('.//w:t/text()')))
    return '\n'.join(parts)
def math_stream(p):
    pieces=[]
    for e in p._p:
        if e.tag in (qn('m:oMath'),qn('m:oMathPara')):
            pieces.append('⟦'+''.join(etree.XPath('.//m:t/text()',namespaces=NS)(e))+'⟧')
        elif e.tag!=qn('w:pPr'):pieces.append(''.join(e.xpath('.//w:t/text()')))
    return ''.join(pieces)


def replace_span(p,start,end,new):
    nodes=p._p.xpath('.//w:t'); old=''.join(t.text or '' for t in nodes)
    assert 0<=start<end<=len(old)
    pos=0; inserted=False
    for t in nodes:
        value=t.text or '';lo=pos;hi=pos+len(value);pos=hi
        if hi<=start or lo>=end:continue
        if not inserted:
            t.text=value[:start-lo]+new+(value[end-lo:] if end<=hi else '')
            inserted=True
        else:t.text=value[max(0,end-lo):] if hi>=end else ''
        if t.text and (t.text[0].isspace() or t.text[-1].isspace()):t.set(qn('xml:space'),'preserve')
    assert prose(p)==old[:start]+new+old[end:]


def replace(p,old,new):
    s=prose(p);assert s.count(old)==1,(old,s)
    start=s.index(old);replace_span(p,start,start+len(old),new)


def set_text(p,new):
    assert not p._p.xpath('.//m:oMath|.//w:drawing|.//w:object')
    old=prose(p);replace_span(p,0,len(old),new)


def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def evidence():
    facts={};provenance=[]
    for label,folder in DATASETS.items():
        for name in ('paired_metrics.csv','method_summary.csv','paired_comparisons.csv','sample_manifest.csv'):
            p=folder/name
            assert p.exists() and sha(p)==sha(PACKET/'experiments'/label/name),(label,name)
            provenance.append({'label':label,'file':name,'source':str(p),'sha256':sha(p)})
    rr=read_csv(DATASETS['N200']/'paired_metrics.csv');assert len(rr)==1000
    for method in ('static_capacity_ladrc','dynamic_capacity_ladrc'):
        rows=[(i+2,r) for i,r in enumerate(rr) if r['method_id']==method];assert len(rows)==200
        n,r=max(rows,key=lambda it:float(it[1]['solver_p95_ms']))
        facts[method]={'max_p95_ms':r['solver_p95_ms'],'case_id':r['case_id'],'csv_row':n}
    assert facts['static_capacity_ladrc']['max_p95_ms']=='1.2868'
    assert facts['dynamic_capacity_ladrc']['max_p95_ms']=='1.1445'
    assert all(v['case_id']=='test_039' for v in facts.values())
    means={}
    for m in sorted({r['method_id'] for r in rr}):
        group=[r for r in rr if r['method_id']==m]
        means[m]={'instant_max':max(float(r['true_current_excess_peak_A']) for r in group),
            'outside_max':max(float(r['true_current_excess_after_grace_A']) for r in group),
            'integral_mean':statistics.fmean(float(r['excess_integral_A_s']) for r in group)}
    s=read_csv(DATASETS['PI40']/'method_summary.csv')
    stat=next((dict(r,csv_row=i+2) for i,r in enumerate(s) if r['method']=='static_capacity_ladrc' and r['metric']=='capacity_share_rms_Nm'))
    c=read_csv(DATASETS['PI40']/'paired_comparisons.csv')
    pair=next((dict(r,csv_row=i+2) for i,r in enumerate(c) if r['cohort']=='all_outcomes_finite_pairs' and r['comparatorMethod']=='static_capacity_ladrc' and r['metric']=='capacity_share_rms_Nm'))
    assert f"{float(stat['mean']):.3f}"=='1164.525'
    assert f"{float(pair['meanDifference']):.3f}"=='-380.208'
    assert f"{float(pair['ciLower95']):.3f}"=='-434.867'
    assert f"{float(pair['ciUpper95']):.3f}"=='-328.320'
    return {'timing_branch':'A, selected explicitly by user','timing':facts,'current_means':means,
            'PI40_static_summary':stat,'PI40_dynamic_minus_static':pair,'provenance':provenance,
            'new_simulations':0,'new_bootstraps':0}


CN='摘要  针对三电机共驱同一叶片时实际支路转矩的比例偏差，建立保留电流、柔性传动与叶片运动的14状态机电耦合模型。利用角动量差在线重构支路转矩，上层自抗扰运动环给出总转矩指令，下层以30 ms柔性传动终点预测和三变量二次规划完成幅值、变化率及总和等式约束下的分配。四类工况200组配对仿真中，相对同外环静态分配，实际比例偏差均方根（RMS）均值下降33.08%，平均差为−395.861 N·m，95%置信区间为[−425.496，−366.691] N·m；独立40组对照中，相对无积分纯前馈分配的平均差为−356.750 N·m。两组角度均方根误差（RMSE）配对差95%置信区间的最大绝对界值均约为各自角度RMSE均值的0.02%，区间跨零，未作等效检验。结果支持所设参数及工况下按上报能力分配比例协调实际出力的组合收益。'
EN='Abstract  Actual branch torques can deviate from reported-capability proportions when three motors drive a common blade through elastic branches. A 14-state electromechanical model retains stator currents, elastic transmission and blade motion. Branch torques are reconstructed from angular-momentum differences. An upper-level active disturbance rejection control motion loop supplies the total torque command. A three-variable quadratic program uses 30 ms terminal predictions under magnitude, rate and sum constraints. Across 200 paired simulations covering four operating conditions, dynamic allocation reduces mean root mean square (RMS) deviation from reported-capability proportions by 33.08% relative to same-outer-loop static allocation. The mean paired difference is −395.861 N·m (95% confidence interval [−425.496, −366.691] N·m). An independent 40-pair comparison with pure-feedforward allocation without allocation integral or back-calculation states gives a mean difference of −356.750 N·m. In both comparisons, the largest absolute 95% confidence bound for the paired angle root mean square error (RMSE) difference is about 0.02% of the respective mean angle RMSE. These intervals cross zero; no equivalence test was performed. The results support the combined allocation benefit within the assumed model and tested operating conditions.'


CN=CN.replace('针对三电机共驱同一叶片时实际支路转矩的比例偏差',
              '针对三电机共驱同一叶片时实际支路转矩偏离上报能力比例的问题')
EN=EN.replace('Branch torques are reconstructed from angular-momentum differences.',
              'Branch torques are reconstructed online using differences in output-side angular momentum.')
EN=EN.replace('These intervals cross zero; no equivalence test was performed.',
              'These confidence intervals cross zero; no equivalence test was performed.')


def mrun(value):
    r=OxmlElement('m:r');rp=OxmlElement('w:rPr');fonts=OxmlElement('w:rFonts')
    for attr in ('ascii','hAnsi','cs','eastAsia'):fonts.set(qn('w:'+attr),'Cambria Math')
    rp.append(fonts);sz=OxmlElement('w:sz');sz.set(qn('w:val'),'20');rp.append(sz);r.append(rp)
    t=OxmlElement('m:t');t.text=value;r.append(t);return r


def accent(base,char):
    a=OxmlElement('m:acc');pr=OxmlElement('m:accPr');ch=OxmlElement('m:chr');ch.set(qn('m:val'),char);pr.append(ch);a.append(pr)
    e=OxmlElement('m:e');e.append(base);a.append(e);return a


def sub(base,letter='i'):
    s=OxmlElement('m:sSub');e=OxmlElement('m:e');e.append(base);s.append(e)
    e=OxmlElement('m:sub');e.append(mrun(letter));s.append(e);return s


def subsup(base):
    s=OxmlElement('m:sSubSup');e=OxmlElement('m:e');e.append(base);s.append(e)
    for tag,v in [('sub','i'),('sup','n')]:
        e=OxmlElement('m:'+tag);e.append(mrun(v));s.append(e)
    return s


def continuous_formula():
    # Exact author-supplied formula, added without modifying any existing formula.
    e=OxmlElement('m:oMath')
    for part in [sub(accent(accent(mrun('τ'),'̂'),'̇')),mrun('='),mrun('λ'),mrun('('),
                 subsup(mrun('f')),mrun('−'),subsup(accent(mrun('p'),'̇')),mrun('−'),sub(accent(mrun('τ'),'̂')),mrun(')')]:e.append(part)
    return e


def insert_formula(p,new):
    set_text(p,new)
    token='⟪连续公式⟫';node=next(t for t in p._p.xpath('.//w:t') if token in (t.text or ''))
    before,after=node.text.split(token);node.text=before
    if before and before[-1].isspace():node.set(qn('xml:space'),'preserve')
    run=node.getparent();m=continuous_formula();run.addnext(m)
    following=OxmlElement('w:r')
    if run.find(qn('w:rPr')) is not None:following.append(deepcopy(run.find(qn('w:rPr'))))
    t=OxmlElement('w:t');t.text=after;following.append(t);m.addnext(following)
    return m


def cloned_paragraph(template,value):
    e=deepcopy(template._p)
    for child in list(e):
        if child.tag!=qn('w:pPr'):e.remove(child)
    r=OxmlElement('w:r')
    if template.runs and template.runs[0]._r.rPr is not None:r.append(deepcopy(template.runs[0]._r.rPr))
    t=OxmlElement('w:t');t.text=value;r.append(t);e.append(r)
    return e


TABLE_ROWS=[
    ['策略','预测项／变化惩罚','直接PI反馈／积分／反算状态','样本集'],
    ['动态分配','有／有','无','主200；反算对照40；PI对照40'],
    ['同外环静态','无／有','无','主200；PI对照40'],
    ['直接转矩PI','无／无','比例误差反馈、积分、反算','PI对照40'],
    ['零增益抗饱和','无／无','仅反算状态','反算对照40'],
    ['无积分纯前馈','无／无','无','反算对照40']]


def add_strategy_table(d,orig):
    table=d.add_table(rows=6,cols=4)
    proto=d.tables[2]._tbl.tblPr # Source third table, unaffected by later insertion order.
    table._tbl.remove(table._tbl.tblPr);table._tbl.insert(0,deepcopy(proto))
    table._tbl.tblPr.find(qn('w:tblW')).set(qn('w:w'),'4365')
    widths=[1020,822,1389,1134]
    grid=table._tbl.tblGrid
    for child in list(grid):grid.remove(child)
    for width in widths:
        col=OxmlElement('w:gridCol');col.set(qn('w:w'),str(width));grid.append(col)
    for ri,row in enumerate(table.rows):
        trpr=row._tr.get_or_add_trPr()
        no_split=OxmlElement('w:cantSplit');trpr.append(no_split)
        if ri==0:trpr.append(OxmlElement('w:tblHeader'))
        for ci,cell in enumerate(row.cells):
            pr=cell._tc.get_or_add_tcPr();pr.find(qn('w:tcW')).set(qn('w:w'),str(widths[ci]))
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            borders=OxmlElement('w:tcBorders')
            for side in ('top','left','bottom','right'):
                border=OxmlElement('w:'+side)
                active=side=='top' and ri==0 or side=='bottom' and ri in (0,5)
                border.set(qn('w:val'),'single' if active else 'nil')
                border.set(qn('w:sz'),'4' if ri==0 and side=='bottom' else '8')
                border.set(qn('w:color'),'000000');borders.append(border)
            pr.insert(1,borders)
            p=cell.paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            f=p.paragraph_format;f.space_before=Pt(0);f.space_after=Pt(0);f.line_spacing=1
            f.keep_with_next=ri==0;f.keep_together=True;f.widow_control=True
            f.first_line_indent=Pt(0);f.left_indent=Pt(0);f.right_indent=Pt(0)
            snap=OxmlElement('w:snapToGrid');snap.set(qn('w:val'),'0')
            pp=p._p.get_or_add_pPr();spacing=pp.find(qn('w:spacing'))
            pp.insert(list(pp).index(spacing) if spacing is not None else 0,snap)
            r=p.add_run(TABLE_ROWS[ri][ci]);r.font.name='Times New Roman';r.font.size=Pt(7.5);r.bold=False
            r._r.rPr.rFonts.set(qn('w:eastAsia'),'黑体' if ri==0 else '宋体')
            r._r.rPr.rFonts.set(qn('w:cs'),'Times New Roman')
    cn=cloned_paragraph(orig[130],'表2  分配策略结构与对照样本集')
    en=cloned_paragraph(orig[131],'Tab.2  Allocation structures and comparison sample sets')
    note=cloned_paragraph(orig[132],'注：各样本集独立，不合并。主从PI、偏差耦合及转矩均衡PI仅用于主实验，见3.1节。')
    anchor=orig[101]._p
    for elem in (cn,en,table._tbl,note):anchor.addnext(elem);anchor=elem
    return table


def package_records():
    out=ROOT/'复核资料_既有记录与统计脚本_20261021.zip'
    inventory=json.loads((PACKET/'experiments'/'inventory.json').read_text(encoding='utf-8'))
    listing=[]
    readme='''# 既有记录复核附件

本附件对应2026年10月21日第二轮精修稿。它汇集既有指标CSV、参数配置、方法标识、样本及测量种子、预先保存的区间和MATLAB统计源码。本轮没有新仿真、重新整定或新bootstrap。

N200为200组、每组5方法的主实验。PI40为独立40组直接PI对照。pureFF40为另一独立40组反算状态及纯前馈对照。PI_low_grid保留独立低增益网格及其已有记录，不与其他批次合并。

各目录sample_manifest.csv保留测试组的真实参数、样本种子及传感器种子；frozen_seed_manifest.csv在原批次存在时同时提供。N200的训练、验证、测试种子规则见code/source/+study/sample.m，方法配置见frozen_selection.mat及code/source/+study/candidate.m。其余批次候选、选择及seed表保持原样。配对bootstrap种子、重复次数及统计口径见paired_comparisons.csv、metadata.json、statistical_notes.txt和相应协议。

MATLAB统计实现及入口保留在各批次code/中，包括source/+study/statistics.m、run_phase94_statistics.m、restats_phase95.m及run_phase96_statistics.m等原有文件（以各目录清单为准）。源码可能依赖原工程路径和完整轨迹，不能仅凭该附件承诺全流程可运行。

原始轨迹范围为未收录全部大体积MAT轨迹，仅收录本清单中的既有参数MAT和逐组指标。瞬时时序、完整积分路径、差模误差传播和完整重现需要相应原始轨迹；本附件不替代它们。

计时采用N200保存的solver_p95_ms。静态200条最大值1.2868 ms、动态1.1445 ms，均为test_039。计时范围见allocate_dynamic.m及metrics.m，不含预测传播和目标函数H、g的构造。MATLAB R2021b有记录；历史CPU、操作系统、实际并发负载、预热方式没有完整绑定记录，未以当前电脑配置回填。

文件清单逐项记录内容SHA256，源文件不作改写。本附件为本地整理供复核，不表示已上传任何公共仓库或提交编辑部。
'''
    with ZipFile(out,'w',compression=ZIP_DEFLATED) as archive:
        archive.writestr('README.md',readme)
        for item in inventory:
            label=item['label'];directory=PACKET/'experiments'/label
            for p in sorted(directory.rglob('*')):
                if not p.is_file():continue
                arc='experiments/'+label+'/'+p.relative_to(directory).as_posix()
                archive.write(p,arc);listing.append({'file':arc,'bytes':p.stat().st_size,'sha256':sha(p)})
        archive.writestr('MANIFEST.json',json.dumps(listing,ensure_ascii=False,indent=2))
    (ROOT/'复核附件清单.md').write_text(readme+'\n\n共收录'+str(len(listing))+'项既有记录及源码。\n',encoding='utf-8')
    return out,listing


def build():
    assert sha(SOURCE)==SOURCE_SHA
    ROOT.mkdir(exist_ok=True)
    facts=evidence();(ROOT/'数值来源核对.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2),encoding='utf-8')
    d=Document(SOURCE);old=Document(SOURCE);orig={i:p for i,p in enumerate(d.paragraphs,1)}
    before={i:math_stream(p) for i,p in orig.items()};log=[]
    assert len(orig)==210
    # All old table references are shifted once, before the new table is inserted.
    shifts=[]
    for i,p in orig.items():
        value=prose(p)
        matches=list(re.finditer(r'(?:表\s*|\bTab\.\s*)([2-6])(?!\d)',value))
        for match in reversed(matches):
            oldref=match.group();newref=oldref[:match.start(1)-match.start()]+str(int(match.group(1))+1)
            replace_span(p,match.start(),match.end(),newref)
            shifts.append({'source_P':i,'before':oldref,'after':newref})
    assert len(compact(CN))<=len(compact(prose(orig[4])))
    assert len(EN.split())<=len(prose(orig[10]).split()) and len(EN)<=len(prose(orig[10]))
    replace(orig[4],prose(orig[4])[4:],CN[4:])
    replace(orig[10],prose(orig[10])[10:],EN[10:])
    replace(orig[16],'这一设置用于刻画功率降额及通信延迟引发的目标比例与实际出力偏离问题。',
        '这一设置以电流限值阶跃表征驱动能力降额，并与上报延迟一并刻画目标比例与实际出力的偏离。')
    inserted=insert_formula(orig[47],
        '式中帽号表示估计值，初始估计由名义弹性关系与初态测量确定。式(3)对应连续重构器⟪连续公式⟫。在每个1 ms区间内令输入近似保持常值，驱动项取梯形平均、角动量导数取一阶差分，即得式(3)的指数递推。滤波带宽需兼顾估计响应与测速噪声抑制。')
    set_text(orig[84],'各策略的分配结构与独立样本集见表2。动态与静态共用角动量差重构、电流换算的电磁转矩反馈和本地电流限幅；预测项包括比例偏差与相对角速度项。')
    replace(orig[91],'式(18)为连续确定性界，插值及噪声误差另计，噪声须有确定上界才可并入。',
        '式(18)为连续确定性界，不含离散近似残差，不能直接作为1 ms实现的误差保证；插值及噪声误差另计，噪声须有确定上界才可并入。')
    replace(orig[101],'零增益方案保留反算状态；为分离该状态的作用，另设不含分配积分与反算状态的无积分纯前馈分配（式(16)），在同一40组样本中与动态分配作配对对比。',
        '为分离零增益方案的反算状态，另设不含分配积分与反算状态的无积分纯前馈分配（式(16)），以同一40组与动态分配对比。')
    replace(orig[104],'第三支路电流限值由80 A降至原值的50%～70%',
        '第三支路电流限值由80 A降至原值的50%～70%（以电流限值作为驱动能力的简化代理）')
    set_text(orig[111],
        '目标转矩取实际三支路转矩总和乘以上报能力比例，比例偏差为实际转矩与目标之差，单位为N·m。该RMS指标衡量实际转矩偏离上报比例的程度；33.08%为其相对静态分配的降幅，不直接量化能力余量、热负荷或寿命。三支路名义减速比与转矩常数乘积相同，故以电流比表示指令能力比；上报延迟时仍按上报值评价。瞬时RMS仅平均三支路，式(20)同时平均支路与时间。')
    replace(orig[115],'跨零仅表明方向未定，未作等效检验。',
        '跨零仅表明方向未定，未作等效检验。各组种子、逐组指标、配置与统计脚本另附，原始轨迹的收录范围见附件说明。')
    replace(orig[149],'指令及η按1 ms记录6 000点，角误差按0.1 ms记录60 001点，未平滑或删点。','')
    set_text(orig[151],'反算状态对照共用上层参数，经8样本验证后以40组、120条测试轨迹比较动态、零增益抗饱和及无积分纯前馈分配，均值与配对差见表5、表6。各策略的状态差异见表2。')
    set_text(orig[164],
        '该桌面批次中，动态与同外环静态分配的求解段耗时P95最大值分别为1.1445 ms和1.2868 ms，均超过1 ms控制周期。计时未覆盖预测传播和QP目标函数组装，不能据此判断嵌入式实现的实时性。后续将在目标硬件上结合负载冲击、能力切换与异常回退工况，评估完整控制任务的最坏执行时间。')
    set_text(orig[167],
        '注：两列电流峰值跨200条取最大，积分列取均值。计时来自同批主实验的桌面MATLAB R2021b记录，范围为三变量QP有效集求解核心段及回退判断，不含预测传播和目标函数组装。P95为单条轨迹耗时第95百分位，表中取200条轨迹P95的最大值。“—”表示未单独采集代数投影计时。')
    replace(orig[181],'静态、动态最大瞬时电流超限均约0.307 A，动态单轨迹QP求解P95最大为0.919 ms。',
        '静态、动态最大瞬时电流超限均约0.307 A；动态桌面求解段P95最大值为1.1445 ms，超过1 ms控制周期，尚需嵌入式优化与实测。')
    # Existing table structures and properties are retained. Only three authorized cells change.
    timing=d.tables[5];cell_changes=[]
    for row,col,new in [(2,3,'0.009 9'),(4,4,'1.2868'),(5,4,'1.1445')]:
        p=timing.cell(row,col).paragraphs[0];previous=prose(p);set_text(p,new)
        cell_changes.append({'original_table':6,'new_table':7,'row':row+1,'column':col+1,'before':previous,'after':new})
    table=add_strategy_table(d,orig)
    replace(orig[118],'表3列出主实验均值。','主实验均值与配对差见表3和图3。')
    anchor=orig[118]._p
    for n in (123,124,125,126):
        block=orig[n]._p;block.getparent().remove(block);anchor.addnext(block);anchor=block
    # Two short response paragraphs may precede the corresponding figure.
    # Do not bind the extra analysis paragraph to the complete image block.
    block=orig[139]._p;block.getparent().remove(block);orig[134]._p.addnext(block)
    orig[134].paragraph_format.keep_with_next=False
    orig[139].paragraph_format.keep_with_next=False
    for i,p in orig.items():
        if before[i]!=math_stream(p):log.append({'source_P':i,'before':before[i],'after':math_stream(p)})
    # Save only document.xml, every other ZIP part stays byte-identical.
    xml=etree.tostring(d._element,xml_declaration=True,encoding='UTF-8',standalone=True)
    with ZipFile(SOURCE) as source, ZipFile(OUT,'w') as dest:
        for info in source.infolist():dest.writestr(info,xml if info.filename=='word/document.xml' else source.read(info.filename))
    package,listing=package_records()
    verify(old,d,orig,inserted,cell_changes)
    metadata={'changes':log,'table_reference_changes':shifts,'table_cell_changes':cell_changes,
        'timing_branch':'A','source':str(SOURCE),'output':str(OUT),'source_sha256':SOURCE_SHA,
        'attachment':str(package),'attachment_files':len(listing)}
    (ROOT/'修改记录.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
    for p in (SOURCE,GUIDE,NUMBERED):
        dest=ROOT/'inputs';dest.mkdir(exist_ok=True);shutil.copy2(p,dest/p.name)
    (ROOT/'原稿可见文字.txt').write_text(visible(old),encoding='utf-8')
    (ROOT/'修改稿可见文字.txt').write_text(visible(d),encoding='utf-8')
    numbered=[]
    n=0
    for block in d._element.body:
        if block.tag==qn('w:p'):
            from docx.text.paragraph import Paragraph
            n+=1;numbered.append(f'[P{n:03}] '+math_stream(Paragraph(block,d._body)))
        elif block.tag==qn('w:tbl'):
            for row in block.findall(qn('w:tr')):
                numbered.append(' | '.join(''.join(cell.xpath('.//w:t/text()')) for cell in row.findall(qn('w:tc'))))
    (ROOT/'精修稿编号文本_20261021.txt').write_text('\n'.join(numbered),encoding='utf-8')
    notes(metadata)
    print(json.dumps({'output':str(OUT),'attachment':str(package),'changed_paragraphs':len(log)},ensure_ascii=False,indent=2))


def verify(old,d,orig,inserted,cell_changes):
    fresh=Document(OUT);checks=[]
    def check(name,value,details=None):
        checks.append({'check':name,'passed':bool(value),'details':details});assert value,(name,details)
    check('source_unchanged',sha(SOURCE)==SOURCE_SHA)
    a=[canonical(m) for m in old._element.xpath('.//m:oMath')]
    b=[canonical(m) for m in fresh._element.xpath('.//m:oMath')]
    check('247_original_math_objects_unchanged',len(a)==247 and len(b)==248 and Counter(b)==Counter(a)+Counter([canonical(inserted)]))
    check('original_math_order_unchanged',[x for x in b if x!=canonical(inserted)]==a)
    check('six_drawings_unchanged',[canonical(e) for e in old._element.xpath('.//w:drawing')]==[canonical(e) for e in fresh._element.xpath('.//w:drawing')])
    check('sections_unchanged',[canonical(e._sectPr) for e in old.sections]==[canonical(e._sectPr) for e in fresh.sections])
    check('original_paragraph_properties_unchanged_except_two_keep_flags',all(canonical(old.paragraphs[i-1]._p.pPr)==canonical(p._p.pPr) for i,p in orig.items() if i not in (134,139)))
    check('seven_tables_with_one_new',len(fresh.tables)==7)
    for i,t in enumerate(old.tables):
        target=fresh.tables[i if i==0 else i+1]
        ac=deepcopy(t._tbl);bc=deepcopy(target._tbl)
        if i==5:
            for e in ac.xpath('.//w:t'):e.text=''
            for e in bc.xpath('.//w:t'):e.text=''
        check('original_table_preserved_'+str(i+1),canonical(ac)==canonical(bc))
    check('new_table_width',fresh.tables[1]._tbl.tblPr.find(qn('w:tblW')).get(qn('w:w'))=='4365')
    with ZipFile(SOURCE) as za,ZipFile(OUT) as zb:
        changed=[name for name in za.namelist() if za.read(name)!=zb.read(name)]
        check('only_document_XML_changed',changed==['word/document.xml'],changed)
        for name in zb.namelist():
            if name.endswith(('.xml','.rels')):etree.fromstring(zb.read(name))
    calls=[]
    for p in fresh.paragraphs:
        if prose(p)=='参考文献':break
        for r in p.runs:
            if CITE.fullmatch(r.text):calls.append((r.text,r.font.color.rgb==RGBColor(255,0,0),r.font.superscript))
    check('23_red_superscript_citations',len(calls)==23 and all(red and sup for _,red,sup in calls),calls)
    refs_start=next(i for i,p in enumerate(fresh.paragraphs) if prose(p)=='参考文献')
    check('all_reference_entries_and_bio_XML_unchanged',
        [canonical(p._p) for p in old.paragraphs[181:]]==[canonical(p._p) for p in fresh.paragraphs[refs_start:]])
    for n in (4,10):
        check('abstract_label_and_fonts_'+str(n),canonical(old.paragraphs[n-1].runs[0]._r)==canonical(orig[n].runs[0]._r)
              and [canonical(r._r.rPr) for r in old.paragraphs[n-1].runs]==[canonical(r._r.rPr) for r in orig[n].runs])
    left=visible(old);right=visible(fresh)
    counts={'visible_characters_before':len(compact(left)),'visible_characters_after':len(compact(right)),
        'Han_before':len(re.findall('[\u4e00-\u9fff]',left)),'Han_after':len(re.findall('[\u4e00-\u9fff]',right)),
        'CN_abstract_before':len(compact(prose(old.paragraphs[3]))),'CN_abstract_after':len(compact(prose(orig[4]))),
        'EN_abstract_words_before':len(prose(old.paragraphs[9]).split()),'EN_abstract_words_after':len(prose(orig[10]).split())}
    counts['visible_change_percent']=100*(counts['visible_characters_after']/counts['visible_characters_before']-1)
    counts['Han_change_percent']=100*(counts['Han_after']/counts['Han_before']-1)
    check('within_2_percent',abs(counts['visible_change_percent'])<=2 and abs(counts['Han_change_percent'])<=2,counts)
    check('abstract_not_longer',counts['CN_abstract_after']<=counts['CN_abstract_before'] and counts['EN_abstract_words_after']<=counts['EN_abstract_words_before'])
    check('no_stale_timing_values',all(v not in right for v in ('0.919','0.998','92%')))
    check('no_body_author_markers',not any(v in right for v in ('【待作者','【需作者','评审指出')))
    check('one_front_English_abstract',sum(prose(p).startswith('Abstract') for p in fresh.paragraphs)==1)
    check('captions_1_through_7',[int(re.match(r'表(\d+)',prose(p)).group(1)) for p in fresh.paragraphs if re.match(r'表\d+\s',prose(p))]==list(range(1,8)))
    badwords=['消融','反算记忆','同源','容量比例','迟报','冻结','有限配对','回算','份额','功率降额','力矩','证实','显著','优于']
    check('terminology_locked',not [w for w in badwords if w in right],[w for w in badwords if w in right])
    numbers=lambda s:set(re.findall(r'\d+(?:\.\d+)?',re.sub(r'(?<=\d)[ \u00a0\u202f]+(?=\d)','',s)))
    added=sorted(numbers(right)-numbers(left));removed=sorted(numbers(left)-numbers(right))
    check('only_authorized_new_number_tokens',not(set(added)-{'1.1445','1.2868','0.0099','7'}),added)
    check('no_unexpected_numeric_loss',not(set(removed)-{'0.919','0.998','0.0100','92','6000','60001'}),removed)
    original_font_failures=[]
    for n,p in orig.items():
        if n==47:continue
        source=old.paragraphs[n-1]
        if [canonical(r._r.rPr) for r in source.runs]!=[canonical(r._r.rPr) for r in p.runs]:original_font_failures.append(n)
    check('original_run_properties_unchanged',not original_font_failures,original_font_failures)
    (ROOT/'对象保护与内容自检.json').write_text(json.dumps({'result':'PASS','checks':checks,'counts':counts,
        'number_tokens_added':added,'number_tokens_removed':removed,'math_objects':248,'unchanged_original_math_objects':247,
        'new_unumbered_math_objects':1,'images':6,'tables':7,'citations':23,'source_sha256':SOURCE_SHA,'output_sha256':sha(OUT)},ensure_ascii=False,indent=2),encoding='utf-8')


def notes(meta):
    parts=['# 第二轮审阅意见精修说明',
        '原稿保持不变，本稿按作者明确选择的计时分支A使用主实验CSV。没有新增仿真、重新整定或重新bootstrap。以下P编号均指本次输入稿，输出稿新增表题后另附新的编号文本。',
        '## 术语与缩写',
        '| 统一写法 | 本轮处理 |\n| --- | --- |\n| 转矩、角动量、比例偏差、上报能力 | 沿用原稿，降额明确由电流限值代理 |\n| RMS | 中英文摘要首次出现写全称 |\n| RMSE | 中英文摘要首次出现写全称 |\n| 反算抗积分饱和、反算状态 | 不换回旧译名 |\n| p、p_i^n、上标p | 仅列极对数重名清单，原公式不替换 |',
        '## 逐段修改',
        '每次补入新说明均压缩同段或相邻的重复文字。核心均值、区间、角度跨零口径、网格下界和待验证的差模传播说明保留。新增连续公式按方案原式插入，仅新增无编号对象；原247个公式XML与顺序不变。关于离散衔接，明确区间内冻结的是输入近似，避免将真实连续输入误称精确采样。']
    for item in meta['changes']:
        n=item['source_P'];parts.extend([f'[P{n:03}]','原文：'+item['before'],'修改：'+item['after'],
            '依据：'+('N1、N4及作者选择分支A；主实验CSV和源码计时范围。' if n in (164,167,181) else
                        'SYN-m1、P010英文术语修正。' if n in (4,10) else
                        'SYN-m5。' if n in (16,104) else
                        'SYN-m3，连续公式按所给表达插入。' if n in (47,91) else
                        'SYN-m7，式(20)保持原样。' if n==111 else
                        'SYN-m2，已实际整理复核附件。' if n==115 else
                        '第4节P149，删去重复的过程性记录说明，积分和控制周期仍见3.2及3.3节。' if n==149 else
                        'SYN-m8，新增策略关系表及表号顺延；只重排现有事实。')])
    parts.extend(['## 表格与表号',
        '新增表2为分配策略结构对照，宽7.70 cm，置于3.1节末的双栏正文流内。原表2至表6依次为表3至表7，正文及英文Tab.引用一并更新。本轮的表7是原电流与求解耗时表，没有恢复已删除的PI候选统计表。',
        '新表头明确“直接PI反馈”，避免把动态分配读取重构信息误写成完全不使用反馈。各行状态与样本归属仍依输入稿P084，不新增方法收益。',
        '\n'.join('| '+str(x['source_P'])+' | '+x['before']+' | '+x['after']+' |' for x in sorted(meta['table_reference_changes'],key=lambda x:x['source_P'])),
        '三处授权数值单元格变更为偏差耦合积分0.0099 A·s、静态P95最大1.2868 ms、动态1.1445 ms。其余原表单元格数字不改。P161的1 164.525及−380.208、[−434.867，−328.320]已经和PI40保存记录逐项确认，原样保留。',
        '## 极对数符号人工修改清单',
        '按SYN-m4只列位置，不改原公式。建议极对数统一改n_p，保留角动量p_i^n和预测标签上标p。',
        '| 位置 | 原写法 | 建议新写法 |\n| --- | --- | --- |\n| P029 | p表示极对数 | n_p表示极对数 |\n| 表1第2行 | 极对数p | 极对数n_p |\n| 式(2)直轴电压项 | pω_i L_q,i i_q,i | n_pω_i L_q,i i_q,i |\n| 式(2)交轴电压项 | pω_i(L_d,i i_d,i+ψ_i) | n_pω_i(L_d,i i_d,i+ψ_i) |\n| 式(2)电磁转矩系数 | (3/2)p | (3/2)n_p |\n| P042 | K_t,i^n=1.5pψ_i^n | K_t,i^n=1.5n_pψ_i^n |',
        '## 图2箭头标注建议',
        '已使用当前稿的实际图2核对，不需要重复上传截图。本轮按方案仅给标注清单，图像字节与尺寸保持不变。',
        '| 信号及起讫 | 建议标注 |\n| --- | --- |\n| 上层运动环至指令可行集与分配模块 | 总转矩给定U_req |\n| ESO至柔性预测模块 | 负载估计M̂ |\n| 角动量差重构至预测初态模块 | 重构转矩τ̂ |\n| 分配模块至本地驱动 | 分配指令U |\n| 电流测量换算至ESO | 已实现电磁输入U^{act,n} |\n| 驱动器上报接口至可行集 | 上报能力I_report |\n| 可行分配至参考折减 | 可行总转矩U_feas（与U_req比较） |',
        '图中宜把“角动量差重构”和“柔性传动预测”明确为相邻处理环节，避免将ESO负载估计理解为转矩重构输入。箭头沿框边连接，保留虚线反馈及半栏可读性。',
        '## 需作者决定',
        '- 极对数改n_p的清单是否由作者在Word中统一执行，按本方案暂不改原公式。',
        '- 图2在原绘图工程中按上述清单标注信号。本轮未替换图片。',
        '- 文末继续只保留一套文首英文摘要，沿用此前明确决定，不新增第二份长摘要。',
        '## 仍缺的材料',
        '- 原计时批次的CPU、操作系统、实际并发负载与预热方式。已有MATLAB R2021b和代码计时边界，未拿当前电脑配置代替历史信息。',
        '- 完整大体积轨迹MAT未打入复核附件，附件说明已明确范围。未据现有CSV声称重现全部时序。',
        '- 被引论文全文及差模误差传播量化结果仍未增加，本轮不扩展原有创新性和机制结论。',
        '## 技能和校验',
        '采用nature-polishing的术语与证据边界规则，使用documents的对象保护和渲染核验流程。minimax-docx的.NET自检为NOT READY，未调用其不可用的SDK管线，也未安装或改变电脑全局软件。原ZIP除document.xml外其余部分逐字节不变；正式交付以Word原生导出PDF逐页检查后的版本为准。'])
    (ROOT/'逐段修改说明与人工处理清单_20261021.md').write_text('\n\n'.join(parts)+'\n',encoding='utf-8')


if __name__=='__main__':build()
