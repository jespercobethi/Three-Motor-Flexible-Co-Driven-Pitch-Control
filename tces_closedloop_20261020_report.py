"""Author-facing paragraph delta and evidence ledger, not a new peer review."""
from tces_closedloop_20261020_context import ROOT,SOURCE,OUT,TEXT,GUIDE,M2,M9,sh
from tces_closedloop_20261020_text import RULES
from pathlib import Path
from collections import Counter
import json,re,shutil,difflib,zipfile
from lxml import etree

REPORT=ROOT/'逐段修改说明与未闭合项_20261020.md'
def sentence_list(s):return [x.strip() for x in re.split(r'(?<=[。！？])|(?<=[.!?])\s+(?=[A-Z(])',s) if x.strip()]
def changed_sentences(a,b):
 aa,bb=sentence_list(a),sentence_list(b);olds=[];news=[]
 for op,a1,a2,b1,b2 in difflib.SequenceMatcher(a=aa,b=bb,autojunk=False).get_opcodes():
  if op!='equal':olds.extend(aa[a1:a2]);news.extend(bb[b1:b2])
 return '\n\n'.join(olds) or '（原句保留，仅新增后述内容。）','\n\n'.join(news) or '（删除重复内容，其余原句保留。）'

def main():
 raw={int(i):s for i,s in re.findall(r'^\[P(\d+)\] (.*)$',TEXT.read_text(encoding='utf-8-sig'),re.M)}
 changes=json.loads((ROOT/'changes.json').read_text(encoding='utf8'))
 check=json.loads((ROOT/'integrity_checks.json').read_text(encoding='utf8'))
 ev=json.loads((ROOT/'materials/evidence.json').read_text(encoding='utf8'))
 def linear(i,s):
  formulas=re.findall('⟦.*?⟧',raw[i])
  return re.sub(r'⟪M(\d+)⟫',lambda m:formulas[int(m.group(1))],s)
 def basis(i):
  if i==101:return 'M2：两批training.csv、candidate_grid.csv及selection.csv；12候选×4训练调用记录。均值按原式(19)核对，越限不是数值失败。'
  if i==161:return '原P161；M9既有正式method_summary.csv与paired_comparisons.csv；M2及原3.1选参边界。未重新计算配对差或区间。'
  if i==176:return 'M1未提供，采用A4分支B；原P176的五个OMML对象原样保留，仅重组其解释。'
  if i==164:return 'A8直接给出的0.919 ms、0.998 ms、1 ms和约92%；未根据新平台自行推算性能。M5硬件资料未提供。'
  if i==181:return 'A9及原P123/P124的已有均值、区间和计数；约16%由闭环指令A9及第5节直接给出，没有自行新增比例计算。'
  if i in (4,10,122,158,180):return 'A2默认方案1；0.02%及配对区间均取原稿和指令A2，未设等效界值、未作等效检验。'
  if i in (13,14,16):return '原段落与C1/C2。保留原文献内容，调整限定词、断句和术语；不新增文献结论。'
  return '原段落及闭环指令对应条目；未引入新的实验数值或结论。'
 lines=['# 正文恢复稿闭环修正：逐段说明与未闭合项','',
  '日期：2026-10-20。编号P001—P210沿用本轮上传TXT，已与输入Word逐段核对，未发现错位。本文件是修改与自检记录，不是新一轮模拟同行评审。',
  f'修正稿：{OUT.name}',
  '作者已明确选择：继续删除表7，仅保留正文说明；继续只保留文首英文摘要；缺文献原文的核对提醒仅写入本说明，正文不加标记。',
  'A2采用指令的默认方案1。M1缺失，A4按分支B处理。M2复用既有固定记录；M9从匹配的既有phase94正式汇总读取，未重跑仿真或bootstrap。','',
  '## 有修改的段落','原文仅摘出本次修改涉及的句子。⟦ ⟧内的线性化公式取自上传TXT；Word原生公式未改。','']
 for r in changes:
  i=r['P'];a,b=changed_sentences(linear(i,r['before']),linear(i,r['after']))
  rule=RULES.get(i,r['items'])
  if i in (118,123,124):rule='C3、A2/A9口径协调'
  lines.extend([f'### [P{i:03}]','原文：'+a,'修改：'+b,'依据：'+rule+'；'+basis(i),''])
 lines.extend(['## 只涉及版面的改动',
  '- B3：图3的图片、中英文题注和表注整组移到P122首次引用之后，排在表3之前；图号和题注文字未改。',
  '- B2：图6整组移到P145之后、4.3标题之前。没有为填栏把4.3标题提前到图6前。',
  '- P139与P140两段响应分析使用段落整体/与下段同页选项，减小前一栏及图5所在栏的长短差；字号、图片尺寸和分栏参数不变。',
  '- B1：图5表注补回(a)(b)(c)身份；B4：P140明确动态1 652.410 N·m、静态2 217.237 N·m。原始曲线与画布未改。','',
  '## 新入文数字与材料来源',
  '原稿全部数值token仍可在修正稿找到；原6张表XML完全相同。以下为新入文或重新引入的关键统计值，不包括原稿内换位置复用的数字。','',
  '| 位置 | 数值 | 直接来源 |','|---|---|---|',
  '| P101 | 0.605079 | M2/phase94/selection.csv第2物理行，training_cost=0.605078698459441；按6位小数显示 |',
  '| P101 | 16/48，且无数值失败 | M2/phase94/training.csv全48条；Ki=27候选对应物理行34—49，共16条电流/转速越限，numeric_failure均0 |',
  '| P101 | 1.098851 | M2/phase95/selection.csv第2物理行，training_cost=1.09885106319671；按6位小数显示 |',
  '| P101 | 1.099494 | M2/phase95/candidate_grid.csv的Kp=0.01、Ki=0候选；training.csv物理行6—9，已保存训练代价均值1.0994937693768918 |',
  '| P101 | 0/48 | M2/phase95/training.csv全48条的越限标志均0 |',
  '| P161 | 静态均值1 164.525 N·m | M9/method_summary.csv第3物理行，mean=1164.52510608351 |',
  '| P161 | 动态−静态−380.208 N·m，95%区间[−434.867，−328.320] N·m | M9/paired_comparisons.csv第8物理行：已存meanDifference=-380.207877661017，ciLower95=-434.866617433482，ciUpper95=-328.320463063858 |',
  '| P164 | 约92% | 本轮指令A8直接给出；未自行产生新实验百分比 |',
  '| P181 | 峰值均值约高16% | 本轮指令A9及第5节已核对信息直接给出；未自行计算新百分比 |','',
  'M2中“条”指候选参数的轨迹调用，同一批4个训练样本在候选间复用，不能把16条越限调用解释为16个独立工况样本。两批训练种子不同；代价只作批内选参，不能跨批比较。',
  'M9来源为D:/Three motors journal/results/s6_observer_pi_full_20261008_171009_307。其metadata.json及selection.csv与已归档M2/phase94字节哈希一致；静态、动态与同观测器PI确实均在这40组中运行。本文因此保留真实3策略/120条构成。',
  'M9只引录既有保存的均值及区间，没有以均值相减补出静态−PI，也没有重算区间。源文件副本及SHA-256在materials/evidence.json；未把这40组同N=200或另一纯前馈40组混合。','',
  '## 条目闭环状态',
  '| 条目 | 状态 | 位置或说明 |','|---|---|---|',
  '| A1 | 完成 | P017删除消融/保持精度/验证有效性，改为比较与评价 |',
  '| A2 | 完成 | P004、P010、P017、P115、P122、P158、P161、P180；主实验/纯前馈引用既有0.02%量级，PI对照仅报告其自身区间，不套用0.02% |',
  '| A3 | 完成 | P161删除未诊断的滞后归因，恢复4样本/候选集限定及原因尚未诊断；Ki=27越限只在P101保留 |',
  '| A4 | 文字分支B完成，量化尚缺 | P176使用沿比例向量分量与总和为零的相对分量（差模），保留未量化及待验证边界；未增加公式 |',
  '| A5 | 已补可用静态结果，完整M9仍缺一项 | P161补静态均值及动态−静态区间；现存汇总无静态−PI区间，未自行补算 |',
  '| A6 | 按作者决定只作正文呈现 | P101补候选均值、近邻与越限说明；不恢复表7，表号仍1—6 |',
  '| A7 | 未完成新增设计用途 | 缺作者M4；P170/P171原有设计目标及组合折中保留，未代选可接受阈值 |',
  '| A8 | 完成 | P164说明桌面求解核心P95约占周期92%，不据此宣称完整任务实时性；缺M5不添硬件 |',
  '| A9 | 完成 | P180改为平均配对差并列；P181补跨零区间、87/200和峰值均值代价，依托改基于 |',
  '| A10 | 完成 | P115说明单比较95%区间、未作多重比较校正 |',
  '| A11 | 未完成四维近邻映射 | M3未提供，P172—P174原有文献内容保留；按作者决定不向正文添加核对标记 |',
  '| A12 | 可选项未添加可用性承诺 | M6不完整，3.2未增加附件已齐备或可复核声明 |',
  '| B1—B4 | 完成 | 图5子图身份及数值归属补齐，图3和图6整组前移 |',
  '| B5 | 按作者决定仅保留文首 | 未恢复文末英文长摘要 |',
  '| C1—C4 | 完成文字处理 | 禁词扫描通过；引言长句按语义拆分并保留5段；3.2/3.3/4.1同节字数未增加；P097补完整起句 |','',
  '## 六项自检',
  '1. 通过：角度结论统一为报告小差值、区间跨零且未作等效检验。正文局部波形“接近”仅描述图形，不替代等效检验。',
  '2. 通过：新入文数值按上表对应M2、M9或作者指令A8/A9；其他数字来自原稿，没有新增百分比或配对差计算。',
  '3. 通过：正文未发现消融、反算记忆、同源、容量比例、极易、颗粒度、保持桨距跟踪精度、有效性、较低的在线计算开销、冻结、有限配对、力矩、份额、回算、迟报，未见非“角动量”的裸“动量”。',
  '4. 通过：仿真/研究设定参数、名义参数、网格角点及下界、两批样本独立、描述性分场景统计、桌面计时、组合项贡献未分离等已有边界保留。未把摘要/结果/结论的必要口径一致当作应删除的重复。',
  '5. 通过：表1—6、图1—6、式(1)—(20)连续；图3在表3之前、图6在4.3标题之前；247个OMML、6表、6图及23处红色上标标引完整。',
  '6. 通过：见下列同口径字数统计。标题、摘要、题注、表格和参考文献均包含；排除空白、页眉页脚及公式。数学和表格的独立XML检查另行通过。',''])
 for name,v in check['counts'].items():
  label='可见字符（含标点、数字和西文字符）' if name=='visible_characters' else '汉字'
  lines.append(f"- {label}：{v['before']}→{v['after']}，编辑字数变化{v['editorial_change_percent']:+.2f}%。")
 for name,v in check['section_counts'].items():lines.append(f"- {name.strip()}节可见字符：{v['before']}→{v['after']}；汉字：{v['Han_before']}→{v['Han_after']}。")
 lines.extend(['','引言P013/P014/P016/P017按中文汉字计，单句最大分别为64/63/61/60字；保留既有5段结构，没有因强制凑句数而删失文献内容。',
  'Word 2016只读导出的最终PDF为10页。全部100 dpi页图已查看；最后一次仅第7页变化，其余页像素哈希一致并复用已查看结果。原字号、图5/6的7.7 cm×9.0 cm及栏宽未改。没有新增空白页或用空段落填充。','',
  '## 需作者决定',
  '- M4：按上报能力比例协调实际出力的具体用途、可接受的角度/峰值折中阈值及应用范围，需要作者决定后才能补写；本轮没有代定。',
  '- M3：[2]、[5]、[6]、[7]的原文要点齐备后，再完成协调变量、柔性动态、测量及能力约束四维映射。提醒保留在本说明，正文不加标记。',
  '- M9：若要报告静态−PI的配对区间，需提供既有结果或另行授权相应统计工作；本轮不补算。',
  '- 已决定且无需重复确认：不恢复表7、不恢复文末英文长摘要、不恢复正文核对标记；A2使用默认方案1。','',
  '## 仍缺的材料／未通过项清单',
  '- A4量化部分：总体及四工况Dρe、30 ms预测传播，以及Dm、Lτ的取值或量级（M1）。文字按分支B已闭合，不等于量化诊断完成。',
  '- A5指定M9的静态−PI配对区间：既有汇总没有该行。已补静态均值和动态−静态区间，未用其他区间代替。',
  '- A7：作者设计用途与可接受折中依据（M4）。',
  '- A11：[2]、[5]、[6]、[7]原文要点（M3）。',
  '- 可选M5：历史计时批次与硬件环境完整映射；没有用当前电脑配置代填历史平台。',
  '- 可选M6：全文逐配对测试指标、方法/种子/选参版本映射、源码和统计入口的完整可复核资料。当前M2/M9副本不等于M6已齐备。',''])
 REPORT.write_text('\n\n'.join(lines),encoding='utf8')
 # Freeze execution sources and a compact script archive for the user's PC.
 names=['tces_closedloop_20261020_context.py','tces_closedloop_20261020_text.py','tces_closedloop_20261020_author.py','tces_closedloop_20261020_report.py','tces_restore_20261020.py','tces_restore_20261020_text.py']
 scripts=ROOT/'scripts';scripts.mkdir(exist_ok=True)
 for name in names:shutil.copy2(Path(__file__).parent/name,scripts/name)
 with zipfile.ZipFile(ROOT/'Python闭环修正脚本_20261020.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in scripts.glob('*.py'):z.write(p,p.name)
 render=json.loads((ROOT/'qa03/render_report.json').read_text(encoding='utf8'));assert render['pdf_pages']==10
 qc={'result':'PASS','DOCX_sha256':sh(OUT),'source_sha256':sh(SOURCE),'render_folder':'qa03','PDF_pages':10,'visually_checked_pages':list(range(1,11)),'all_100dpi_pages_checked':True,'font_and_image_size_changes':0,'scientific_new_calculations':0,'new_simulations':0,'new_bootstraps':0,'supported_revision_complete':True,'remaining_evidence_items':['M1','M3','M4','M9 static-minus-PI interval','optional M5','optional M6']}
 (ROOT/'final_qa.json').write_text(json.dumps(qc,ensure_ascii=False,indent=2),encoding='utf8')
 files=[OUT,REPORT,ROOT/'integrity_checks.json',ROOT/'final_qa.json',ROOT/'Python闭环修正脚本_20261020.zip']
 manifest=[{'path':p.name,'bytes':p.stat().st_size,'sha256':sh(p)} for p in files]
 (ROOT/'交付文件_SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'report':str(REPORT),'changed_paragraphs':len(changes),'PDF_pages':10,'docx_bytes':OUT.stat().st_size,'output_sha256':sh(OUT)},ensure_ascii=False))

if __name__=='__main__':main()
