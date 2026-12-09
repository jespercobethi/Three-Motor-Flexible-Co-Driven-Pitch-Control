from __future__ import annotations
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版/闭环稿独立审阅_20261020')
facts=json.loads((ROOT/'audit'/'checked_values.json').read_text(encoding='utf-8'))
findings=[]

def add(ident,status,location,claim,evidence,check,result,impact,resolution,overlap='none identified'):
    findings.append(dict(audit_id=ident,status=status,location=location,claim_pointer=claim,
        evidence_pointer=evidence,check=check,result=result,impact=impact,resolution_test=resolution,reviewer_overlap=overlap))

add('AUD-01','passed','全文及只读材料包','当前审阅使用同一不可变稿件和来源。',
    'release/individual_reports_frozen.json；packet/manifest.json',
    '核对稿件和650项文件哈希，验证三份报告锁定时间早于audit_started_UTC。',
    '材料包清单SHA256为23d2ce4c2713b8d5b4c982ee81a4b8b869df90b8c3f825a58d4199a431a9c3af。三报告全锁定后才启动本核查。',
    '输入和审阅时序可追溯。','保留已锁定文件。')
add('AUD-02','passed','P106、P114；表2、表4','主实验200组×5方法，两项独立40组各3方法，四工况等权。',
    'experiments/{N200,PI40,pureFF40}/paired_metrics.csv与sample_manifest.csv；audit/checked_values.json的cohorts',
    '按case_id与method_id逐组计数并核对配对参数、噪声种子和异常标志。',
    'N200共1000行、200组、每类50组；另两项各120行、40组、每类10组。配对清单除方法标识外一致，未见重复方法样本键、非有限主指标或失败轨迹。',
    '组数、配对单位和分母与正文相符。','区间仅解释为所设等权混合仿真分布下的均值不确定性。')
add('AUD-03','passed','摘要P004；P118、P127、P158、P161、P180至P181；表2、表4至表5',
    '主要均值、百分比与配对差来自保存的逐轨迹结果。',
    'experiments/{N200,PI40,pureFF40}/paired_metrics.csv及paired_comparisons.csv；audit/checked_values.json的means、paired_checks、percentages',
    '从既有CSV重算均值、逐组差值及正负计数，核对已保存置信区间。没有重新bootstrap。',
    '33.082043%和54.022621%分别舍入为33.08%和54.02%。核心配对差为−395.8607706、−356.7498947、−602.8469822和−380.2078777 N·m，与正文舍入一致。所有检查的保存均值差与逐组重算之差不超过1.82×10⁻¹²。各正文区间与已有记录相符。',
    '核心协调收益的算术及记录对应通过。CI仅完成保存值对读，不等同于独立重建。',
    '保留有限模型、工况范围及跨零不等于等效的解释。')
add('AUD-04','passed','P128至P132；表3','四工况比例偏差均值下降，重载角度均值略升。',
    'N200/sample_manifest.csv的class及paired_metrics.csv；audit/checked_values.json的four_class_values',
    '按原class分组计算两方法均值并比较，差值由全精度均值计算。',
    '比例偏差四类差为约−339.816、−480.690、−357.734、−405.202 N·m。重载角度动态0.2103452059°、静态0.2103353017°。表内差值不应由已舍入均值二次相减。',
    '工况方向及正文负面结果与记录相符。','保持全精度计算后统一舍入。')
add('AUD-05','passed','P101；式(19)','两批PI候选、选择参数和训练失败数依冻结记录叙述。',
    'PI40及PI_low_grid的candidate_grid.csv、training.csv、selection.csv；N200/code/source/+study/evaluate.m；audit/checked_values.json的training_checks',
    '核对两批12候选、48轨迹，按原顺序每4条汇总代价，并核算式(19)。',
    '原网格选0.05与3 s⁻¹，代价0.6050786985；16/48条电流及转速越限、无数值失败。低网格选0与0，代价1.0988510632，邻点0.01与0为1.0994937694，0/48条越限。式(19)残差低于4.7×10⁻¹³。两批样本不同，代价不可直接横比。',
    '当前正文的结构及参数说明符合所供记录。','保留两批样本和候选范围的限定。')
add('AUD-06','confirmed_internal_error','表6 T6R5至T6R6；P164；P181',
    '动态与静态的200轨迹求解段P95最大值为0.919 ms与0.998 ms。',
    'N200/paired_metrics.csv第195、196行，行号含表头；N200/code/source/+coord/metrics.m第22行；allocate_dynamic.m第14至26行',
    '分别对200条solver_p95_ms取最大值，与表6及其表注定义直接比较。',
    '供审N200 CSV的静态最大值为1.2868 ms、动态为1.1445 ms，均来自test_039。与稿件0.998及0.919 ms不一致，差异超出舍入误差。该项确认的是稿件与当前供审来源不一致，尚不能判定另一计时批次是否存在。',
    '当前耗时数值及“约占1 ms周期92%”不能由所给N200记录支持。此问题不改写已核对的协调RMS收益，但应在投稿前关闭。',
    '若表6指本N200批次，按该CSV统一更新表6、4.5节及结论；若采用独立稳态计时，提供逐轨迹记录、批次标识、样本覆盖、计时和预热规则，重新命名该表列并说明与主实验的关系。',
    '独立报告未提出这一数值矛盾；R2-m2仅提出计时环境说明不足，不能视作数值矛盾共识。')
add('AUD-07','confirmed_internal_error','表6 T6R3积分列',
    '偏差耦合200条轨迹电流超限积分的均值显示为0.0100 A·s。',
    'N200/paired_metrics.csv的v2_capacity_adapted行；audit/checked_values.json的table6_source_values',
    '跨200条求excess_integral_A_s均值，按表内4位小数直接舍入。',
    '原始均值0.0099497236065 A·s，直接取4位小数为0.0099 A·s，稿件为0.0100 A·s。可能涉及二次舍入，但本包未记载此过程。',
    '属于末位舍入不一致，不影响方法方向或限流结论。','整表由全精度均值一次舍入，修正该单元格。')
add('AUD-08','provenance_gap','P164、P167；表6',
    '桌面求解计时代表可比较、可核查的实现成本。',
    'N200/metadata.json；phase80_90_protocol.md的计算执行补记；allocate_dynamic.m第14至26行；P167',
    '核查已给计时范围、环境与运行计划。',
    'MATLAB版本和计时包围的求解段可以查到，协议记录了至多4个独立MATLAB后台进程的调度计划。包内没有绑定表6数字的完整CPU、操作系统、实际并发负载、预热与运行批次记录。计时不覆盖H、g构造、预测和完整控制任务。',
    '目前不能比较端到端复杂度、确认硬实时性，或解释AUD-06的来源切换。','绑定实际计时批次与平台说明，继续单独报告完整控制任务WCET尚未验证。','R2-m2')
add('AUD-09','passed','P106、P115；独立实验划分',
    '训练、验证与测试彼此独立，三项主要测试不混合。',
    'PI40、PI_low_grid、pureFF40/frozen_seed_manifest.csv；N200/code/source/+study/sample.m第3行；各sample_manifest.csv',
    '核对现有种子表的split集合及三项主要测试的sample_seed交集。',
    'PI40与低增益批各为4训练、8验证、40测试，pureFF40为8验证、40测试，各自种子和传感器种子交集为空。三项主要测试种子交集为空。N200源码给出独立split基数；本包未含其全部训练轨迹，不能把种子核对说成全流程泄漏排除。',
    '在所提供清单与种子层面未见样本复用。','公开说明仍需关联配置、种子表和运行入口，见R1-m1。','R1-m1涉及公开复现说明，非已发现数据泄漏。')
add('AUD-10','passed','表4至表6；P159、P176',
    '相同舍入值及部分重复结果并非已证实复制错误。',
    'pureFF40/paired_metrics.csv、sample_manifest.csv；N200/paired_metrics.csv；式(20)',
    '核对零增益与前馈10个比例偏差完全相同样本的类别，并比较静动态未舍入电流峰值。',
    '10个相同样本全部属于正常类，未在其余类发现相同该指标。两方法在无反算激活时允许得到相同输出。静动态瞬时电流峰值分别为0.3067389575与0.3066752965 A，仅舍入后同为0.307 A。未见可据此认定复制的证据。',
    '重复显示有合理算法与舍入解释，不升级为数据错误。','保留方法状态定义；不据种子或重复末位判断AIGC或科研不端。')
add('AUD-11','passed','式(20)、P112、P115、P176',
    '比例偏差与绝对重构误差有不同统计口径，Dρρ=0只抵消沿ρ分量。',
    'N200/paired_metrics.csv；式(20)；P112、P176；audit/checked_values.json',
    '核对非负RMS、量纲、重构均值与投影代数，核对角度区间相对尺度。',
    '主指标非负且有限；重构均值1851.8768629 N·m与1851.877一致。Dρρ=ρ−ρ(1ᵀρ)=0，在不等比例时不等于任意等幅共模抵消。N200与纯前馈角度区间最大绝对界约占各自动态均值0.0200%与0.0155%，约0.02%的文字可由舍入解释，未建立统计等效。',
    '没有发现把两类RMS直接作大小优劣比较或把跨零当等效的内部错误。','差模误差及预测传播仍按P176作为待验证解释。')
add('AUD-12','passed','图1至图6及各图注；图表编号',
    '图号、图注与所显示对象和单位对应。',
    'figures/Fig1.png至Fig6.png；P024、P039、P124、P136、P142、P147及相应图注',
    '逐图目视检查结构、坐标量纲、子图顺序及图3数值标注。',
    '六幅图的主要对象和子图顺序可与当前正文对应。图3数值与保存比较值一致，图5和图6是各3行的独立图。图2关键箭头未标信号的问题属于解释清晰度，见R3-m3。未由图片反推出未提供的逐点时序。',
    '未发现图表错号或图3统计注记错误。','局部增强图2信号标签；时域逐点复核须使用相应原轨迹。','R3-m3仅涉及图2表达。')
add('AUD-13','not_assessable','所有仿真结果与文献创新性比较',
    '全部时序、积分路径和被引方法技术差异均已独立重现或验证。',
    'packet/README.md；experiments/inventory.json；参考文献P183至P207',
    '检查本包材料覆盖范围。',
    '包内有原生稿、图、CSV、配置和源码，但没有全部大体积轨迹MAT或被引论文全文。本轮没有运行MATLAB、仿真或bootstrap，不能确认每个时刻的RMS计算，也不能逐篇确认排他性新颖性。',
    '统计记录一致不等于全流程重现；此边界也不自动构成结果错误。','如需完成独立重现或文献原文核验，应另提供相应材料与任务范围。')
add('AUD-14','passed','原生DOCX全篇',
    '本轮只审阅，不改动公式、图片、表格及引用。',
    'manuscript.docx的word/document.xml；稿件SHA256；audit/checked_values.json的document_integrity',
    '核对原稿哈希及XML对象数量、正文引文格式和遗留核对标记。',
    '原稿SHA256仍为15362ebaccf4d56086556bdf3206c43ecdd7085111aa72d82c14b749a3c4a5f7。共210个正文段落、247个m:oMath、6图、6表、4个逻辑分节。23处正文文献标引均保持FF0000红色；未见【需作者核对原文】。',
    '本轮无稿件修改，不存在本轮重写损坏原对象的问题。','后续若修订，继续以副本和XML保护方式操作。')

payload={'title':'三报告锁定后的独立一致性核查','created_UTC':datetime.now(timezone.utc).isoformat(),
    'packet_sha256':facts['packet_sha256'],'scope':'只读已有记录，不产生新仿真或bootstrap，不回写独立报告。',
    'findings':findings,'status_counts':{status:sum(x['status']==status for x in findings) for status in sorted({x['status'] for x in findings})}}
out=ROOT/'audit'
jsonpath=out/'forensic_audit.json'
jsonpath.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
parts=['# 审阅后的独立一致性核查','本核查在三份独立报告全部锁定后执行，不是第四份评审，也未向评审上下文回传。只检查现有来源和保存统计，没有运行新仿真或bootstrap。',
       '核心协调统计对应通过。发现一项需要投稿前核清的耗时来源矛盾，以及一项表内末位舍入问题。它们与三份报告的原始判断分别保留。']
labels={'location':'位置','claim_pointer':'被核对陈述','evidence_pointer':'来源','check':'核查方法','result':'结果','impact':'影响','resolution_test':'解决条件','reviewer_overlap':'与独立意见的关系'}
for item in findings:
    parts.extend([f"## {item['audit_id']}",f"**状态** `{item['status']}`"])
    for key,label in labels.items():parts.append(f"**{label}**  {item[key]}")
mdpath=out/'forensic_audit.md';mdpath.write_text('\n\n'.join(parts)+'\n',encoding='utf-8')
freeze={'finalized_UTC':datetime.now(timezone.utc).isoformat(),'packet_sha256':facts['packet_sha256'],
    'report_md_sha256':hashlib.sha256(mdpath.read_bytes()).hexdigest(),'report_json_sha256':hashlib.sha256(jsonpath.read_bytes()).hexdigest()}
(out/'FINALIZED.json').write_text(json.dumps(freeze,indent=2),encoding='utf-8')
for p in (mdpath,jsonpath,out/'FINALIZED.json'):p.chmod(0o444)
print(json.dumps({'written':str(mdpath),'status_counts':payload['status_counts']},ensure_ascii=False,indent=2))
