"""Post-freeze audit and narrowly scoped production corrections."""
from tces_20261020_inventory import ROOT,NS,xp,sh
from tces_20261020_build import OUT
from pathlib import Path
from copy import deepcopy
from collections import Counter
import csv,json,zipfile,math,statistics,sys
from lxml import etree
from docx.oxml.ns import qn

sys.stdout.reconfigure(encoding='utf8')

def node(parent,tag):
    n=parent.find(qn(tag))
    if n is None:
        from docx.oxml import OxmlElement
        n=OxmlElement(tag);parent.append(n)
    return n

def text_replace(p,old,new):
    ts=xp(p,'.//w:t');full=''.join(t.text or '' for t in ts)
    if old not in full:return False
    a=full.index(old);b=a+len(old);pos=0;inserted=False
    for t in ts:
        s=t.text or '';lo=pos;hi=pos+len(s);pos=hi
        if hi<=a or lo>=b:continue
        if not inserted:
            t.text=s[:a-lo]+new+(s[b-lo:] if b<=hi else '')
            inserted=True
        else:t.text=s[max(0,b-lo):] if hi>=b else ''
    assert ''.join(t.text or '' for t in ts)==full.replace(old,new,1)
    return True

def audit():
    reports=json.loads((ROOT/'reviews/冻结清单.json').read_text(encoding='utf8'))
    for r in reports:
        assert sh(Path(r['md']))==r['md_sha256'] and sh(Path(r['json']))==r['json_sha256']
    packet=ROOT/'review_packet'
    for r in json.loads((packet/'manifest.json').read_text(encoding='utf8')):
        assert sh(packet/r['path'])==r['sha256']
    findings=[]
    def add(id,status,claim,ev,check,result,impact,resolution,overlap='none'):
        findings.append({'audit_id':id,'status':status,'claim_pointer':claim,'evidence_pointer':ev,'check':check,'result':result,'impact':impact,'resolution_test':resolution,'reviewer_overlap':overlap})
    add('A01','passed','评审包和三份报告保持不可变。','review_packet/manifest.json；reviews/冻结清单.json','逐项重算SHA-256。','53项包内文件及6个MD/JSON文件均匹配。','审后工作未污染盲审。','保持冻结文件不改。')
    arithmetic={
        'main_difference':800.742-1196.603,
        'reduction_percent':100*(1196.603-800.742)/1196.603,
        'purefeedforward_difference':783.951-1140.701,
        'zero_gain_difference':783.951-1149.729,
        'feedforward_minus_zero':1140.701-1149.729,
        'angle_master_reduction_percent':100*(.140470-.064585)/.140470,
        'four_scene_difference_mean':statistics.mean([-339.816,-480.690,-357.734,-405.202]),
        'total_main_trajectories':200*5,
        'each_extra_trajectories':40*3}
    add('A02','passed','摘要、表2至表5、结果和结论的显示均值差与百分比一致。','表2至表5；4.1、4.3和结论','用已显示数值检算，不重算置信区间。',arithmetic,'未发现显示数值的确定矛盾。均值末位舍入差不作数据错误。','主置信区间仍需逐组数据复算。')
    batches=[]
    for batch in ('phase94','phase95'):
        base=packet/'PI_training'/batch
        def load(name):
            with (base/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
        tr=load('training.csv');gr=load('candidate_grid.csv');se=load('selection.csv')[0];sd=load('frozen_seed_manifest.csv')
        assert len(tr)==48 and len(gr)==12
        candidates=[];max_residual=0
        for i,g in enumerate(gr):
            rs=tr[i*4:i*4+4];costs=[]
            for r in rs:
                v=float(r['angle_rmse_deg'])/.1+.2*float(r['capacity_share_rms_Nm'])/2000+.05*float(r['tau_peak_Nm'])/80000+100*float(r['failure'])
                costs.append(v);max_residual=max(max_residual,abs(v-float(r['cost'])))
            candidates.append({'choice':int(g['choice']),'Kp':float(g['Kp_dimensionless']),'Ki':float(g['Ki_per_second']),
                               'mean_cost_recomputed':statistics.mean(costs),'failure_count':sum(int(r['failure']) for r in rs),
                               'numeric_failure_count':sum(int(r['numeric_failure']) for r in rs),
                               'current_failure_count':sum(int(r['current_failure']) for r in rs),
                               'speed_failure_count':sum(int(r['speed_failure']) for r in rs),
                               'mean_share_RMS_Nm':statistics.mean(float(r['capacity_share_rms_Nm']) for r in rs)})
        order=sorted(candidates,key=lambda x:x['mean_cost_recomputed'])
        assert order[0]['choice']==int(se['choice']) and abs(order[0]['mean_cost_recomputed']-float(se['training_cost']))<1e-10
        batches.append({'batch':batch,'training_seeds':[r['sample_seed'] for r in sd if r['split']=='train'],'candidates':candidates,
                        'selected':se,'next_best_cost_gap':order[1]['mean_cost_recomputed']-order[0]['mean_cost_recomputed'],
                        'total_failure_count':sum(int(r['failure']) for r in tr),'max_row_cost_residual':max_residual})
    assert not(set(batches[0]['training_seeds'])&set(batches[1]['training_seeds']))
    add('A03','passed','PI两轮冻结选择与既有训练结果一致。','PI_training两批training.csv、candidate_grid.csv、selection.csv、frozen_seed_manifest.csv；式(19)','每候选四行汇总，重建24个候选的批内均值与失败分项。',batches,
        '两轮训练种子不同，原批16条有限物理失败，扩展批0条；原网格和低增益批次胜者均正确。两批最优代价不能横比为同样本扩大网格结论。',
        '可将已有候选代价及失败分项整理成可读附件；不推为任意反馈分配的全局最优性。','R1-m1、R2-M3、R3-M1')
    add('A04','not_assessable','主测试和独立对照的95%区间、劣化计数可独立复算。','review_packet清单；3.3；表2至表6','确认统计单位与可见原始材料范围。','描述采用按组配对自助法，四场景等权；没有提供完整测试逐组指标及完整统计入口，本次未复算任何主置信区间、劣化计数或求解P95。',
        '缺少复核材料，不等于已证实统计错误。','补最小逐配对指标、身份映射、版本及统计入口，无须先重跑全部仿真。','R1-M2')
    add('A05','provenance_gap','代数抵消和连续界可说明反馈及预测信息可靠。','式(14)、式(18)、5.2','核对Dρ=I−ρ1ᵀ及1ᵀρ=1的代数范围；区分确定界与含高斯噪声离散系统。',
        'Dρρ=0仅抵消沿比例向量的误差。稿件已正确限定，但总体/分工况Dρe、30 ms传播和实验对应Dm、Lτ未提供；1851.877与800.742为不同指标，数值比不能直接证明失效或可靠。',
        '影响机制解释与适用边界，不能由这两个RMS大小推翻实际出力指标。','补既有日志诊断或将机制解释维持为待验证解释。','R1-M1、R2-M3、R3-M2')
    add('A06','unresolved_input_needed','表6计时来源及其工程意义。','4.5、表6及表注','核对计时范围，未将桌面P95等同最坏执行时间。','正文限定桌面MATLAB QP核心段且0.919 ms约占1 ms的91.9%，没有完整任务WCET证据；原始计时批次和硬件说明仍待核对。',
        '不能把求解开销排序扩为完整控制实时保证，也不能由P95大小判定数据错误。','补原始批次、硬件环境和测量段记录。','R1-M2、R2-M2、R3-m4')
    add('A07','confirmed_internal_error','计时待核对标记指向表7。','审阅快照P155，全文实际仅表1至表6','检查全文编号与该引用。','原串表7指错，实际计时表为表6；错误跨不同字体run，首轮逐节点替换未命中。','局部编辑错误，非统计错误。','交付版仅将该7改为6，保留未核实的作者提示。','R1-m2、R2-m1、R3-m4')
    add('A08','confirmed_internal_error','新排版六表为完整三线表。','word/document.xml的tblBorders与首末行tcBorders；PDF表1、表6','核对表级与单元格边线冲突。','首行top=nil及末行bottom=nil覆盖了表级边线，实际缺完整顶/底线。','属于新排版的格式缺陷。','交付版统一首行顶线、表头底线与末行底线，保持所有数据和结构。','R3-m3')
    add('A09','confirmed_internal_error','图6全部灰虚线均表示静态策略。','图6(a)图例与图6注释','直接对照图内指令/上界/下界与注释。','(a)灰虚线还表示有效界，原全图概括不准确。','局部图注歧义，不改变曲线或实验结果。','将静态/动态线型说明限定到(b)、(c)；图5图内键的建议另保留。','R3-m2')
    add('A10','passed','格式稿与正式上传要求可混同。','sources/gpt (1).md；sources/tces_submission.html；Word和PDF预览','对照适用阶段和数量。','5关键词、16参考文献满足当前两来源数量范围，前后两份英文摘要完整；具名DOCX为本次模板核查，官网匿名Word上传是另一步骤。',
        '不把具名核查稿当作匿名投稿违规，也不宣称已经可直接上传。','实际投稿前按系统要求另做匿名和上传格式核对。','R3 journal_fit')
    data={'audit_date':'2026-10-20','run_after_all_reviews_frozen':True,'new_simulations':0,'new_bootstraps':0,'source_scope':'current immutable packet only','findings':findings,'status_counts':dict(Counter(f['status'] for f in findings))}
    (ROOT/'审后独立一致性审计.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    lines=['# 审后独立一致性审计','', '在三份评审冻结后另行执行。未向评审回传，未改任何原报告，未运行仿真或bootstrap。','']
    for f in findings:
        lines.extend([f"## {f['audit_id']}　{f['status']}",f['claim_pointer'],f"证据位置　{f['evidence_pointer']}",f"核查　{f['check']}",
                      '结果　'+(json.dumps(f['result'],ensure_ascii=False) if not isinstance(f['result'],str) else f['result']),f"含义　{f['impact']}",f"处理　{f['resolution_test']}",f"独立评审对应　{f['reviewer_overlap']}",''])
    (ROOT/'审后独立一致性审计.md').write_text('\n\n'.join(lines),encoding='utf8')

def production_corrections():
    frozen=ROOT/'review_packet/manuscript.docx';before=sh(frozen)
    assert sh(OUT)==before,'Unexpected edit before post-review correction'
    with zipfile.ZipFile(OUT) as z:payload={i.filename:z.read(i.filename) for i in z.infolist()};infos=z.infolist()
    root=etree.fromstring(payload['word/document.xml']);old=deepcopy(root)
    changes=[]
    for p in xp(root,'./w:body/w:p'):
        if text_replace(p,'表7计时','表6计时'):changes.append('旧计时表号7改为当前表6，作者核对提示保留。')
        txt=''.join(xp(p,'.//w:t/text()'))
        if '动态第三支路指令及有效界' in txt:
            assert text_replace(p,'灰虚线为同外环静态、黑实线为动态。','（b）、（c）中灰虚线为同外环静态、黑实线为动态。')
            changes.append('图6静态/动态线型说明限定至(b)、(c)，图内曲线不变。')
        if txt=='作者简介':
            pr=node(p,'w:pPr');ind=node(pr,'w:ind');ind.set(qn('w:right'),'2971')
            changes.append('作者简介上方横线限定为约3 cm短线。')
    tables=xp(root,'./w:body/w:tbl')
    for tbl in tables:
        rows=tbl.findall(qn('w:tr'))
        for ri,tr in enumerate(rows):
            for tc in tr.findall(qn('w:tc')):
                bd=node(node(tc,'w:tcPr'),'w:tcBorders')
                for edge in ('top','bottom'):
                    x=node(bd,'w:'+edge)
                    enabled=(ri==0 and edge in ('top','bottom')) or (ri==len(rows)-1 and edge=='bottom')
                    x.set(qn('w:val'),'single' if enabled else 'nil')
                    x.set(qn('w:sz'),'4' if ri==0 and edge=='bottom' else '8')
                    x.set(qn('w:color'),'000000')
                rank={n:i for i,n in enumerate('top left bottom right insideH insideV tl2br tr2bl'.split())}
                bd[:]=sorted(list(bd),key=lambda e:rank.get(etree.QName(e).localname,99))
    changes.append('六表明确设置首行顶线、表头线及末行底线。')
    assert len(changes)==4
    canon=lambda es:[etree.tostring(e,method='c14n',exclusive=True) for e in es]
    assert canon(xp(old,'.//m:oMath'))==canon(xp(root,'.//m:oMath'))
    assert canon(xp(old,'.//w:drawing'))==canon(xp(root,'.//w:drawing'))
    assert xp(old,'.//w:tbl//w:t/text()')==xp(root,'.//w:tbl//w:t/text()')
    updated=etree.tostring(root,encoding='UTF-8',xml_declaration=True,standalone=True)
    with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED) as z:
        for info in infos:z.writestr(info,updated if info.filename=='word/document.xml' else payload[info.filename])
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None
        assert all(z.read(k)==v for k,v in payload.items() if k!='word/document.xml')
    record={'reviewed_sha256':before,'final_sha256':sh(OUT),'changes':changes,'all_other_package_parts_identical':True,'OMML_exact_after_freeze':True,'image_drawing_exact_after_freeze':True,'data_table_text_exact_after_freeze':True,'reviewer_reports_unchanged':True}
    (ROOT/'审后排版小修记录.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(record,ensure_ascii=False))

if __name__=='__main__':
    audit();production_corrections()
