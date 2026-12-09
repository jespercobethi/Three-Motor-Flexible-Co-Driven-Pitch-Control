"""Localized, source-preserving response to the six text revision requests."""
from pathlib import Path
from copy import deepcopy
from io import BytesIO
import hashlib,json,re,zipfile
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
from precise_round2_inventory import ROOT,SOURCE,BASE,NS,xp,stream

helper=BASE/'分阶段方案修订_20261019/apply_staged_revision.py'
H={'__file__':str(helper),'__name__':'localized_text_helpers'}
exec(compile(helper.read_text(encoding='utf8').split('TERMS =')[0],str(helper),'exec'),H)
update=H['update'];canon=H['canon']
INV=json.loads((ROOT/'input_inventory.json').read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def normalized(s):return re.sub(r'\s+','',s).replace('（','(').replace('）',')')
def find(doc,prefix):
    found=[p for p in doc.paragraphs if normalized(stream(p)[0]).startswith(normalized(prefix))]
    assert len(found)==1,(prefix,len(found));return found[0]
def txtroot(r):return '\n'.join(''.join(xp(p,'.//w:t/text()')) for p in xp(r,'.//w:p'))
BASELINE=('主实验设置限幅投影主从PI、限幅投影偏差耦合控制、限幅投影转矩均衡PI、同外环静态分配和动态分配五种策略。'
 '后两种共用上层ESO变桨运动环、角动量差转矩观测器、参考轨迹动态折减、电流换算的电磁转矩反馈及本地电流限幅，仅动态分配额外计入预测转矩比例偏差和支路相对角速度项。'
 '前三种基准保留原控制拓扑，增加相同的上报能力与指令变化率约束。主从PI以支路1折算角速度为反馈，经位置比例环与速度PI环生成总转矩基准；主轴取本周期总转矩的三分之一，从轴沿用前周期投影前的主轴分配比例。'
 '偏差耦合控制由各支路离散ESO速度环叠加相对平均转速的比例、限幅积分及滤波微分补偿，系数为0.85、8 s⁻¹、0.045 s，微分滤波时间常数为2 ms。'
 '转矩均衡PI以叶片速度闭合总转矩环，按名义弹性、阻尼关系估计支路转矩，对偏离三支路均值的部分施加0.15、0.6 s⁻¹的比例积分补偿；积分和补偿均去均值，补偿幅值限为最小名义支路能力的30%。'
 '三种基准先完成原限流与状态更新，再按式(6)、式(7)确定有效界和可行总转矩，将按上报能力比例形成的基准与原指令的零均值差量叠加后作欧氏投影。'
 '主从PI与转矩均衡PI根据投影前后总指令差执行反算抗积分饱和，增益取各自速度带宽；偏差耦合控制不增加这一共同PI反算。')
PI=('同观测器直接转矩PI仅整定分配层增益，上层变桨运动环参数不变，反算抗积分饱和增益同取Kaw=60 s⁻¹。'
 '原候选网格为Kp∈{0.05,0.15,0.3,0.6}、Ki∈{3,9,27} s⁻¹，按式(19)在四个训练样本上的平均代价选出⟪M0⟫、⟪M1⟫ s⁻¹，二者均处于网格下界。'
 '随后将候选范围扩展为Kp∈{0,0.01,0.02,0.05}、Ki∈{0,1,3} s⁻¹，选出⟪M2⟫，但保留反算抗积分饱和状态，形成零增益抗饱和分配。'
 '为分离该反算状态的影响，另设不含分配积分与反算状态的无积分纯前馈分配，在同一40组独立样本中与动态分配、零增益抗饱和分配对照。')
MECHANISM=('无积分纯前馈分配不含指令变化惩罚，动态分配相对该基准仍得到较小的平均比例偏差，支持角动量差支路转矩重构、柔性传动终点预测与受约束二次规划的组合收益。'
 '现有实验评价的是联合分配机制的整体收益，尚未逐项分离预测转矩偏差项、相对角速度阻尼项、初值重构及30 ms预测时域的贡献。'
 '同时，重载工况角度均值略增、扰动初段局部瞬时偏差较高及峰值转矩均值略升，说明运动跟踪、出力比例与峰值抑制之间仍有折中。'
 '后续可采用单因素灵敏度分析，进一步分离各子项的独立作用。')
PRIOR=('与既有研究相比，文献[2]的同齿圈算例采用刚性联接模型和PI同步器，研究同一叶片多执行器的转矩同步；其建模与本文包含柔性支路和时变上报能力约束的工况不同。'
 '电磁转矩均衡及转速偏差耦合[3,4]关注电机侧转矩和转速协调，无源运动分解[8]将整体跟踪与内部相对运动分开设计，双电机位置预测[9]与稳态损耗分配[10]分别关注转角协同和参考电磁转矩寻优。'
 '本文针对无轴系扭矩传感器的三电机柔性共驱变桨系统，将支路弹性、阻尼与电流跟随滞后纳入名义预测，以常规可测信号重构叶片侧实际传递转矩，并在上报能力的幅值、变化率及总和约束下动态按比例分配。'
 '整机变桨降载[13]和独立变桨[14,15]面向另一层级的气动载荷目标，与叶片内部支路协调互补。')
FIG5=('注：（a）动态分配支路转矩；（b）同外环静态分配支路转矩；（c）瞬时比例偏差RMS。'
 '实线为实际转矩，虚线为上报能力分配比例目标；支路1、2、3依次以黑、深灰、浅灰区分（未降额的支路1与支路2目标虚线完全重合，实际转矩实线高度贴近而形成上部曲线簇，下部曲线为降额后的支路3）。'
 '目标为上报能力分配比例乘以实际支路转矩总和，仅用于离线评价。状态按0.1 ms记录，共60 001点，未平滑或删点。')
TIMING=('注：两列电流峰值跨200条取最大，积分列取均值。基于桌面环境（MATLAB R2021b）采集各控制周期调用三变量QP有效集求解核心段（含可行集回退判断）的耗时；'
 'P95为单条轨迹耗时的第95百分位，表中再取200条轨迹P95的最大值。“—”表示未单独采集代数投影计时。')
ERROR=('实际转矩向量⟪M0⟫与重构误差⟪M1⟫均用N·m；当⟪M2⟫时，分别用估计转矩和实际转矩计算的瞬时比例偏差之差为⟪M3⟫。'
 '代数关系⟪M4⟫仅说明沿上报比例向量方向的误差分量可以抵消，不能推广为任意等幅共模误差都不进入目标。'
 '因此，第4.1节的总体重构RMS与实际比例偏差RMS应分别评价，上述代数关系不能替代对实际闭环中相对分量重构误差幅值分布及其在30 ms预测窗内传播特性的实证诊断；式(18)的确定性上界仍需由相应模型偏差和转矩变化率确定。'
 '后续可作分工况相对误差分解与预测传播分析，定量考察观测带宽及模型失配对协调性能的影响边界。')

def body_font_and_refs(p,caption=False):
    # Do not touch OMML, pPr or existing plain-text characters. Only ensure the
    # inserted text inherits the ordinary body font, not a label's bold style.
    for r in p.runs:
        if not r.text:continue
        rp=r._r.get_or_add_rPr()
        fonts=rp.find(qn('w:rFonts'))
        if fonts is not None:
            fonts.set(qn('w:ascii'),'Times New Roman');fonts.set(qn('w:hAnsi'),'Times New Roman')
            if not caption:fonts.set(qn('w:eastAsia'),'宋体')
        if not caption:
            from docx.shared import Pt
            r.font.size=Pt(10.5)

def edit_one(code):
    info=INV[code];src=Path(info['source']);d=Document(src)
    before=etree.fromstring(d._element.xml.encode());changes=[]
    def revise(key,p,new,caption=False):
        old=stream(p)[0];pr=canon(p._p.pPr) if p._p.pPr is not None else None
        if code=='drive':new=re.sub(r'(?<=\d) (?=\d)','',new)
        update(p,new)
        body_font_and_refs(p,caption)
        assert (canon(p._p.pPr) if p._p.pPr is not None else None)==pr
        changes.append({'request':key,'paragraph':list(d.paragraphs).index(p) if False else next(i+1 for i,x in enumerate(d.paragraphs) if x._p is p._p),'before':old,'after':new})
    p=find(d,'摘要：');old=stream(p)[0]
    oldlast='结果表明实际出力比例偏差减小；结果基于仿真与假设参数。'
    assert oldlast in old
    revise('1 摘要末句',p,old.replace(oldlast,'结果显示，该方案在设定工况下减小了各支路实际出力相对上报能力分配比例的动态偏差；结论基于仿真与假设参数。'),True)
    p=find(d,'式(18)为连续确定性界');old=stream(p)[0]
    start=old.index('当0<ωoΔ<2')
    revise('2 稳定条件',p,old[:start]+'当满足0<ωoΔ<2且ωc>0、kβ>0时，上述名义离散观测器与连续理想运动外环各自满足渐近稳定条件。该结论限于上述名义、局部假设，不构成完整柔性饱和闭环的稳定性证明。')
    revise('3a 基线结构',find(d,'主实验比较五种策略'),BASELINE)
    revise('3b PI网格',find(d,'直接转矩PI保持上层不变'),PI)
    revise('4a 图5图注',find(d,'注：（a）动态支路转矩'),FIG5,True)
    revise('4b 图6图题',find(d,'图6  重载降额时指令边界'),'图6  重载降额工况下指令边界、速率折减与角度误差',True)
    revise('5 表6计时注',find(d,'注：两列电流峰值跨200条'),TIMING,True)
    revise('6a 组合机制',find(d,'现有证据支持角动量重构'),MECHANISM)
    revise('6b 文献映射',find(d,'相较刚性同齿圈同步'),PRIOR)
    p=find(d,'实际向量⟪M0⟫');old=stream(p)[0]
    ph=''.join(re.findall(r'【待作者[^】]*】',old))
    revise('6c 相对误差边界',p,ERROR+ph)
    out=ROOT/f'三电机共驱叶片变桨协调控制仿真研究_{info["journal"]}_六项意见文字修订稿_20261019.docx'
    bio=BytesIO();d.save(bio)
    with zipfile.ZipFile(src) as a,zipfile.ZipFile(BytesIO(bio.getvalue())) as b,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for member in a.infolist():z.writestr(member,b.read('word/document.xml') if member.filename=='word/document.xml' else a.read(member.filename))
    check=Document(out);after=etree.fromstring(check._element.xml.encode())
    assert len(d.paragraphs)==len(Document(src).paragraphs)
    for expression in ('.//m:oMath','.//w:object','.//w:drawing','.//w:tbl','.//w:sectPr','.//w:pPr'):
        assert [canon(x) for x in xp(before,expression)]==[canon(x) for x in xp(after,expression)],expression
    assert re.findall(r'【待作者[^】]*】',txtroot(before))==re.findall(r'【待作者[^】]*】',txtroot(after))
    refs=H['citation_audit'](after,etree.fromstring(check.styles.element.xml.encode()))
    assert all(c['red'] and c['times_new_roman'] and c['superscript'] for c in refs)
    assert sha(src)==info['sha256']
    with zipfile.ZipFile(src) as a,zipfile.ZipFile(out) as b:
        assert all(a.read(name)==b.read(name) for name in a.namelist() if name!='word/document.xml')
    result={'journal':info['journal'],'source':str(src),'source_sha256':sha(src),'output':str(out),'sha256':sha(out),'OMML':247,'protected_xml_identical':['m:oMath','w:drawing','w:tbl','w:sectPr','w:pPr','w:object'],'all_other_parts_identical':True,'citations':refs,'changes':changes,'frozen_parameter_choice':'User confirmed preserving frozen implementation and grids.'}
    (ROOT/f'{code}_revision_verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'journal':info['journal'],'output':str(out),'changes':len(changes),'protected_xml':'PASS','citations':'PASS'},ensure_ascii=False))
if __name__=='__main__':
    for code in ('ateee','drive'):edit_one(code)
