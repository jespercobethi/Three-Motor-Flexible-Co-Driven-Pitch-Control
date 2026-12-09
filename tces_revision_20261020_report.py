"""Author-facing change ledger, source provenance, and honest open-item list."""
from tces_revision_20261020_context import ROOT,SOURCE,TEMPLATE,GUIDE,TEXT,NS,xp,sh,body_count,PRIOR
from tces_revision_20261020_author import OUT,DRAFT
from pathlib import Path
from collections import Counter
import json,re,shutil,sys,difflib,hashlib
from docx import Document

REPORT=ROOT/'逐段修改说明与待补材料清单_20261020.md'
SCRIPTS=['tces_revision_20261020_context.py','tces_revision_20261020_edits.py','tces_revision_20261020_figures.py','tces_revision_20261020_figure_qa.py','tces_revision_20261020_author.py','tces_revision_20261020_verify.py','tces_revision_20261020_report.py','tces_20261020_build.py','tces_20261020_inventory.py']

def sentences(s):
 return [x.strip() for x in re.split(r'(?<=[。！？])|(?<=[.!?])\s+(?=[A-Z(])',s) if x.strip()]
def excerpts(a,b):
 aa,bb=sentences(a),sentences(b);old=[];new=[]
 for op,a1,a2,b1,b2 in difflib.SequenceMatcher(a=aa,b=bb,autojunk=False).get_opcodes():
  if op!='equal':old.extend(aa[a1:a2]);new.extend(bb[b1:b2])
 return '\n\n'.join(old) or '（原句保留；此处新增说明。）','\n\n'.join(new) or '（删除上述重复或过程注记，其限定已并入正文相应位置。）'

def main():
 raw={int(n):v for n,v in re.findall(r'^\[P(\d+)\] (.*)$',TEXT.read_text(encoding='utf-8-sig'),re.M)}
 log=json.loads((ROOT/'work/content_changes.json').read_text(encoding='utf8'))
 def linear(i,s):
  formula=re.findall('⟦.*?⟧',raw[i])
  return re.sub(r'⟪M(\d+)⟫',lambda m:formula[int(m.group(1))],s)
 proof={4:'R2-M1、R2-M2；原P004及P173–P175，贡献限于所设仿真下的组合收益。',
  10:'术语锁定与英文同步；原P010，reported drive capability保留“比例”含义。',
  14:'R2-M1；M3未提供，原句保留并加作者核对标记，不补写文献结论。',
  16:'R2-M1、文字意见；原P016，ADRC/ESO展开名保留。',
  76:'R3-m1；原P076及P080–P082，策略差别移至2.4末尾集中表述。',
  82:'R3-m1；原P076、P078–P082；M8既有metadata.json和run_phase94.m。',
  92:'R3-m1、段落意见；仅重排原P092，保留所有基准内部参数及其不同反算路径。',
  96:'Minor术语意见；原P096，“冻结”改“固定”，保留网格角点和8样本验证限定。',
  97:'C2（R1-m1、R2-M3、R3-M1）；M2两批CSV与固定选参记录；完整网格移至表7注。',
  121:'C1（R1-M1、R2-M3、R3-M2）分支B；M1缺失，保留不同RMS不可直接判定的边界。',
  130:'文字意见与R3-m2；原P130–P132和原始图4，保留时刻、负载及全时序范围。',
  131:'文字意见；原P131，保留初段局部偏差与峰值边界。',
  132:'R3-m2及版面意见；原P132、P149、图5和图6完整原始曲线。',
  145:'Minor术语意见；原P145，仅“有限配对”改“有效配对”。',
  149:'R3-m2；图5原始数据与新图内线型键，区分(a)(b)实际/目标与(c)静态/动态。',
  150:'E3处理（M7未提供）；原P150，保留已有差值和计数，边界转入5.1。',
  152:'C2与C1分支B；M2候选数据、原P152结果。选参不推为任意反馈分配的结论。',
  154:'Minor文字意见；原P154，瞬时/窗外超限、回退及变化率放宽数值不变。',
  155:'R1-M2、R2-M2、R3-m4；原P155和表6。M5不完整，保留桌面QP核心段与完整任务的区别。',
  158:'R1-M2、R3-m4；原表6计时说明。M5不完整，不写“计时硬件见附件”的未兑现声明。',
  161:'R2-M2；原P161及既有设计目标。M4未提供，不补造用途或可接受阈值。',
  162:'R2-M2、E3、组合机制边界；原P162、P175及表6；M4/M7缺失，仅集中已有折中与限制。',
  163:'R2-M1；M3未提供，文献原句保留、拆段并标记需核对，不声称完成[5]–[7]逐维比较。',
  165:'E2处理（M7未提供）；原P165估算保留为待验证假设，不新增实验。',
  166:'C1分支B；原P166的五个OMML对象原样保留，连续确定性界不扩展为含噪离散闭环保证。',
  171:'R3-m2；图6原始数据，(a)有效界线型与(b)(c)策略线型分别解释。',
  208:'英文同步；原P208及修订中文，仍明确假设参数与离线实际转矩。',
  209:'英文同步与文字意见；原P209，First/Second/Third，保留11状态、30 ms、1 ms及0.1 ms等设定。',
  211:'英文同步；C1分支B、E3与既有组合机制限制。未增加实验或实机效果论断。'}
 d=Document(OUT);v=json.loads((ROOT/'完整性与模板检查.json').read_text(encoding='utf8'))
 lines=['# 电工技术学报稿：逐段修改说明与待补材料清单','',
 '完成日期：2026-10-20。按作者选择，仅处理现有材料支持的内容；随后使用所给DOCX模板的副本套版。本文档是修订记录，不是新一轮模拟评审。',
 f'输出稿：{OUT.name}',f'内容来源：{SOURCE}',f'模板原件：{TEMPLATE}',
 '原稿与模板原件的SHA-256保持不变。模板副本作为实际包底稿，示例正文、示例插图及无关作者内容全部替换。',
 '正文汉字：5813→5571，低于5600目标。口径为引言至结论，含标题；排除公式、表格、图表题注、摘要、参考文献和核对标记。Word 2016导出的实际PDF为10页，英文长摘要占1页。',
 '', '## 有改动的段落','P编号沿用作者上传的母稿编号，不是新稿物理段落序号。⟦ ⟧内公式线性文本取自作者编号TXT；DOCX中原生公式对象未重写。','']
 for r in sorted(log,key=lambda r:(r['P'],r.get('insertion',False))):
  i=r['P'];a,b=linear(i,r['before']),linear(i,r['after'])
  if r.get('insertion'):a='（2.4节原末段后新增集中说明，正文不新增策略对照表。）';b=linear(i,r['after'])
  elif i in (14,163):a=linear(i,r['before']);b=linear(i,r['after'])
  else:a,b=excerpts(a,b)
  lines.extend([f'### [P{i:03}]'+('（新增说明）' if r.get('insertion') else ''),'原文：'+a,'修改：'+b,'依据：'+proof.get(i,'原段落及修改方案文字意见。'),''])
 lines.extend(['## 新增表7及数字来源','表号1–6和式号1–20不变，只新增表7及Tab.7。表7置于表6之后，3.1和4.4前引表7。原6张表结构和数据不变。',
  '表7共6行（含表头）、5列，宽4365 dxa（约7.70 cm），禁止自动调整列宽；三条横线分别显式落在首行顶、首行底和末行底。',
  '列：批次 | (Kp, Ki) | 平均代价 | 比例偏差RMS/(N·m) | 越限数/轨迹数。批次1为原网格，批次2为低增益网格。',''])
 records=json.loads((ROOT/'materials/M2_table7_rows.json').read_text(encoding='utf8'))
 lines.extend(['| 批次 | 候选 | 平均代价（表内6位） | 比例偏差RMS（N·m） | 越限 | training.csv数据行（不计表头） |', '|---|---|---:|---:|---:|---|'])
 for i,r in enumerate(records):
  kp='*' if isinstance(r['Kp'],str) else f"{r['Kp']:g}"
  row=r.get('CSV_data_rows',r.get('source_rows'))
  lines.append(f"| {r['batch']} | ({kp}, {r['Ki']:g}) | {r['mean_cost']:.6f} | {r['RMS_Nm']:.3f} | {r['flagged']}/{r['n']} | {row} |")
 lines.extend(['','*合并行为Ki=27的4个候选、每候选4条轨迹，均值针对16条调用轨迹汇总，组内越限16/16；全批为16/48。四个候选重复使用本批4个训练样本，不能解释为16个独立工况样本。电流和转速越限标志均有16条，数值失败为0。',
  '每批48条训练记录、12个候选；候选平均代价按原式(19)核算并与selection.csv一致。两批训练种子无交集，不能跨批比较平均代价。低增益近邻差约0.000643来自M2同批候选之差。',
  '全精度候选与物理CSV行号见materials/M2_candidates_verified.json；所选五行见materials/M2_table7_rows.json。原始CSV和固定代码记录位于materials/M2/phase94与phase95。','',
  '## 图与模板处理','图1–4原始图片字节和尺寸保留。图5、6根据原始CSV重新导出，所有21条曲线的全量x/y数组与来源数据逐值相同，无平滑、删点或重采样。图5新增支路灰阶和实际/目标线型键；图6区分指令、上界、下界，以及静态/动态键。',
  '图5、6各宽7.7 cm、高9.0 cm，内部3行1列，直接位于双栏正文。图4→图5→图6顺序保持，三图出现在相应文字附近，图6已从5.2后前移。题注与图片共同保留，未增加空白占位段或空白页。',
  '模板页尺寸、页边距、页眉页脚位置按实际DOCX模板复制。原稿的1/2/1栏逻辑保留；二级标题中文仍黑体不加粗；正文字体、公式制表位及红色标引保留。模板继承的字符扩展归零以保持紧凑。未虚构卷期、基金或出版日期。','',
  '## 需作者决定',
  '- M3：核对文献[2]、[5]、[6]、[7]原文及P014/P163比较口径。原句保留，稿内仅两处【需作者核对原文】；尚未完成四维原创性映射。',
  '- M4：如需补工程应用动机，应由作者给出按上报比例分配的用途以及可接受的角度、峰值与计算折中阈值。本轮只集中既有目标与数据，不代拟阈值。',
  '- 拟删数字本轮全部保留，未执行删除：偏差耦合0.85、8 s⁻¹、0.045 s、2 ms；均衡PI的0.15、0.6 s⁻¹、30%。',
  '- 当前为具名核查稿，作者简介与邮箱按原稿保留；正式上传时再根据期刊系统要求制作匿名版本。','',
  '## 仍缺的材料',
  '- M1：总体及四类工况相对分量重构误差Dρe、30 ms终点预测误差、Dm及Lτ量级。本轮采用分支B，式(18)无新增数值上界。',
  '- M3：上述近邻文献的原文关键段，至少覆盖协调变量、柔性动态、测量与时变约束。',
  '- M4：作者确认的设计用途和折中阈值。',
  '- M5：原始计时批次、CPU/内存/操作系统、计时脚本及批次与MATLAB版本的完整映射。现有桌面MATLAB R2021b/核心段说明保留，表6注明确尚待核对。',
  '- M6：完整主实验和两个对照的逐配对测试指标、种子/方法/选参版本映射、可运行统计入口，以及完整计时来源。未向正文添加“附件已整理齐备”的声明。',
  '- M7为可选资料：未新增E2单因素或E3静态/纯前馈对照仿真，不将其写为必须重跑实验。','',
  '## 复核附件清单与状态（内部草案，未宣称已可独立复现全文）',
  '| 项目 | 状态 | 本轮位置或缺项 |','|---|---|---|',
  '| 两批PI候选与选参 | 已有并核对 | materials/M2，24候选、96训练调用记录 |',
  '| 两批PI种子与方法映射 | 已有并核对 | 各批frozen_seed_manifest.csv及metadata.json |',
  '| 直接PI对照策略构成 | 已核对 | M8_verified_methods.json：静态、动态、同观测器直接转矩PI |',
  '| 图5、6来源与曲线数组 | 已核对 | figures/data_and_style_verification.json；外部原始CSV哈希 |',
  '| 主实验与两项对照逐配对测试指标 | 尚未组成完整附件 | 不能据现有训练表替代测试配对资料 |',
  '| 动态分配、重构、预测源码版本链 | 尚需完整整理 | 现有批次入口不等于全文源码包齐备 |',
  '| 统计入口与区间复算链 | 尚缺完整材料 | 本轮未重算主置信区间或bootstrap |',
  '| 计时批次与硬件环境 | 尚缺 | M5 |','',
  '## 自检结果',
  f'- 通过：{v["OMML_canonical_identical_count"]}个OMML逐一规范XML一致；公式编号和数学符号未改。',
  f'- 通过：{v["citation_count"]}处正文标引保持红色、Times New Roman和上标，[1]–[16]的引用组合与原稿相同；25段中英文参考文献原样保留。',
  '- 通过：普通西文与数字仍为Times New Roman；二级标题中文黑体不加粗；原6表结构/数据及图1–4原图保留。',
  '- 通过：全文表1–7、图1–6顺序正确；图5、6仍在双栏正文内，公式(9)等未转为通栏。',
  '- 通过：E1–E4和计时过程占位已转换为正式限制说明；M3两处核对标记按方案保留。',
  '- 通过：未将区间跨零写成相当、等效或无差异；未扩展为任意反馈分配结论；两批PI训练仍分批说明。',
  '- 通过：保留假设参数、名义参数、网格角点、增益下界、描述性分工况统计、桌面计时、磁链估算假设、未逐项消融等已有边界。',
  '- 通过：新增统计数字仅由M2提供；M8仅核对已有策略构成；其余数字来自原稿。没有新增仿真或bootstrap。',
  '- 通过：5571汉字（规定口径），全文PDF 10页。逐页查看全部10张100 dpi页图，未见大块内部留白、图片裁切、公式串栏或表格断裂。',
  '- 技术门槛：58项完整性/模板检查通过；业务XSD仅按其类型定义检验页几何投影，另检验包关系和基本XML结构。MiniMax .NET CLI和完整ECMA-376校验未运行，不作相应声明。',
  '- 图件审计：图5、6的PDF字形最小7.5 pt，碰撞与面板对齐检查通过。通用源代码预检只识别无衬线字体，对宋体/Times New Roman报字体项；此项遵照作者字体要求保留，并由实际嵌入字体核对替代。PNG为DOCX所用600 dpi，TIFF非本次交付要求。',
  '- 术语例外：“等效速度/等效建模”等物理术语及文献题名原样保留；不把通用禁词要求误用于物理等效建模或参考文献。',''])
 REPORT.write_text('\n\n'.join(lines),encoding='utf8')
 # A plainly marked editor-facing draft checklist, not a false availability claim.
 checklist=ROOT/'复核附件清单_状态草案_20261020.txt'
 checklist.write_text('复核附件状态草案（2026-10-20）\n当前不是已齐备的投稿附件声明。\n\n'+
  '\n'.join(x.replace('|','  ') for x in lines[lines.index('## 复核附件清单与状态（内部草案，未宣称已可独立复现全文）')+1:lines.index('## 自检结果')]),encoding='utf8')
 scripts=ROOT/'scripts';scripts.mkdir(exist_ok=True)
 for name in SCRIPTS:shutil.copy2(Path(__file__).parent/name,scripts/name)
 # Runtime-aware font verification and per-page content extents.
 sys.path.insert(0,'D:/Three motors journal/paper/template_format_20261013/电气传动模板版/三次审阅与图件精修_20261015/tools/figure_vendor')
 import fitz
 fonts={}
 for n in (5,6):
  with fitz.open(ROOT/f'figures/fig{n}.pdf') as f:
   fonts[n]=sorted({x[3] for page in f for x in page.get_fonts()})
  assert all(any(k in name for k in ('TimesNewRoman','SimSun')) for name in fonts[n]),fonts[n]
 layout=[]
 with fitz.open(ROOT/'qa02/preview.pdf') as f:
  assert len(f)==10
  for i,page in enumerate(f,1):
   blocks=page.get_text('blocks');body=[b for b in blocks if b[1]>110]
   layout.append({'page':i,'width_pt':page.rect.width,'height_pt':page.rect.height,'body_bottom_pt':max(b[3] for b in body),'manually_viewed_100dpi':True,'notes':'No clipping, broken table, column intrusion or large internal blank area observed.'})
 qa={'figure_fonts':fonts,'font_detector_exception':'User-required SimSun + Times New Roman take precedence over generic sans-serif rule. PDF glyphs and sizes verified.','PNG_dpi':600,'figure_size_mm':[77,90],'page_count':10,'pages':layout,'final_docx_sha256':sh(OUT),'Word_opened_read_only':True,'native_Word_version':'16.0','review_not_repeated':True}
 (ROOT/'版面与图件人工核查.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf8')
 manifest=[]
 for folder in ('inputs','materials','scripts','figures'):
  for p in (ROOT/folder).rglob('*'):
   if p.is_file():manifest.append({'path':str(p.relative_to(ROOT)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':sh(p)})
 for p in (OUT,REPORT,checklist,ROOT/'完整性与模板检查.json',ROOT/'版面与图件人工核查.json'):
  manifest.append({'path':p.name,'bytes':p.stat().st_size,'sha256':sh(p)})
 (ROOT/'交付文件清单_SHA256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'change_entries':len(log),'report':str(REPORT),'manifest_files':len(manifest),'fonts':fonts},ensure_ascii=False))

if __name__=='__main__':main()
