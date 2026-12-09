from pathlib import Path
from lxml import etree
from copy import deepcopy
import json,hashlib,shutil
from docx import Document
from docx.oxml.ns import qn

BASE=Path(r'D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015')
FIG=BASE/'图1至图5_术语统一重绘_20261015'
SOURCE=FIG/'三电机共同叶片变桨协调控制仿真研究_图1至图5重绘更新版_20261015.docx'
ROOT=BASE/'三审与单栏紧凑修订_20261016'
PACK=ROOT/'immutable_packet'
PACK.mkdir(parents=True,exist_ok=True)
(ROOT/'reviews').mkdir(exist_ok=True)
shutil.copy2(SOURCE,PACK/'manuscript.docx')
shutil.copy2(FIG/'word_render_01/preview.pdf',PACK/'manuscript.pdf')
M='http://schemas.openxmlformats.org/officeDocument/2006/math'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
def mtag(n):return etree.QName(n).localname
def child(n,key):return n.find('{'+M+'}'+key)
def val(n,key,default=''):
 e=n.find('.//{'+M+'}'+key)
 return default if e is None else e.get('{'+M+'}val',default)
def tex(n):
 if n is None:return ''
 t=mtag(n)
 if t.endswith('Pr'):return ''
 if t in ('t','delText'):return n.text or ''
 if t=='f':return r'\frac{'+tex(child(n,'num'))+'}{'+tex(child(n,'den'))+'}'
 if t=='sSub':return '{'+tex(child(n,'e'))+'}_{'+tex(child(n,'sub'))+'}'
 if t=='sSup':return '{'+tex(child(n,'e'))+'}^{'+tex(child(n,'sup'))+'}'
 if t=='sSubSup':return '{'+tex(child(n,'e'))+'}_{'+tex(child(n,'sub'))+'}^{'+tex(child(n,'sup'))+'}'
 if t=='rad':return r'\sqrt['+tex(child(n,'deg'))+']{'+tex(child(n,'e'))+'}'
 if t=='m':return r'\begin{matrix}'+r'\\'.join('&'.join(tex(e) for e in row if mtag(e)=='e') for row in n if mtag(row)=='mr')+r'\end{matrix}'
 if t=='eqArr':return r'\begin{aligned}'+r'\\'.join(tex(e) for e in n if mtag(e)=='e')+r'\end{aligned}'
 if t=='d':return r'\left'+val(n,'begChr','(')+','.join(tex(e) for e in n if mtag(e)=='e')+r'\right'+val(n,'endChr',')')
 if t=='nary':return val(n,'chr','∫')+'_{'+tex(child(n,'sub'))+'}^{'+tex(child(n,'sup'))+'}'+tex(child(n,'e'))
 if t=='acc':
  cmd={'̂':r'\hat','̇':r'\dot','̈':r'\ddot','̃':r'\tilde'}.get(val(n,'chr'),r'\overset{'+val(n,'chr')+'}')
  return cmd+'{'+tex(child(n,'e'))+'}'
 if t=='bar':return r'\overline{'+tex(child(n,'e'))+'}'
 if t=='limLow':return r'\underset{'+tex(child(n,'lim'))+'}{'+tex(child(n,'e'))+'}'
 return ''.join(tex(c) for c in n)
def para(e):
 s=''
 for c in e:
  if c.tag=='{'+M+'}oMath':s+='$'+tex(c)+'$'
  elif c.tag=='{'+M+'}oMathPara':s+='$$'+tex(c)+'$$'
  elif c.tag=='{'+W+'}t':s+=c.text or ''
  elif c.tag=='{'+W+'}tab':s+='  '
  elif c.tag=='{'+W+'}br':s+='\n'
  elif c.tag in ('{'+W+'}drawing','{'+W+'}pict','{'+W+'}object'):s+='[图对象，见PDF]'
  elif c.tag not in ('{'+W+'}pPr','{'+W+'}rPr'):s+=para(c)
 return s
d=Document(SOURCE);lines=[];blocks=[];pi=0;ti=0
for e in d._element.body:
 if e.tag==qn('w:p'):
  text=para(e);b={'paragraph_index':pi,'anchor':f'P{pi:03d}','text':text}
  blocks.append(b);lines+=['### '+b['anchor'],text,''];pi+=1
 elif e.tag==qn('w:tbl'):
  ti+=1;rows=[[para(c._tc) for c in row.cells] for row in d.tables[ti-1].rows]
  lines+=['### T'+str(ti),*[' | '.join(row) for row in rows],'']
(PACK/'manuscript_anchored.md').write_text('\n'.join(lines),encoding='utf-8')
(PACK/'paragraphs.json').write_text(json.dumps(blocks,ensure_ascii=False,indent=2),encoding='utf-8')
for i in (1,2):shutil.copy2(FIG/'visio'/(f'图{i}_'+('三电机共驱变桨柔性传动结构' if i==1 else '三电机共驱变桨协调控制信息流')+'.png'),PACK/f'figure{i}.png')
for i in (3,4,5):shutil.copy2(FIG/f'corrected_figures/图{i}_Origin矢量文字校正版.png',PACK/f'figure{i}.png')
rules='''# 共同审查依据与边界

输入是同一份完整中文仿真研究论文，含5图、7表和20个编号公式，基于2026年10月15日图件更新版冻结。
以manuscript.docx和PDF为原始依据。manuscript_anchored.md只是机械提取，OMML的LaTeX近似转写可能失去粗斜体或复杂符号，不得将提取器伪差认定为论文错误。必要时查看PDF及原生公式XML。使用节号、公式号、图表号和P编号锚定，不凭猜测写行号。
评审背景是国内电气工程专业期刊《电气传动》，以仿真论文的技术贡献、模型与推导正确性、比较与复现可信度、证据边界及清楚表达判断投稿前成熟度。本轮不声称已核验该刊最新具体政策，也不把Nature跨学科广度当作该刊硬性录用条件。
共同五轴为originality、scientific importance、interdisciplinary readership、technical soundness、readability for nonspecialists。Nature技能本地editorial criteria只作为审查方法依据，不声称官方审稿身份或录用决定。
可见证据仅此packet的论文、图和公式。未附本轮可执行源代码、原始逐样本数值、采样清单、设备测试或外部文献全文。不要读取其他项目历史、memory、其他审稿或主代理讨论，不外部检索，不运行新仿真。缺材料只能标不可评估，不得凭空定性数据错误或要求仿真论文必须有实物试验才可成立。
每一实质意见有稳定R#-M#/R#-m#、claim_pointer、evidence_pointer、解释及关闭检验。Major显示Blocking Yes或No，仅当前中心主张不能成立才Yes。无需凑数量。Minor不阻断。
报告中文，不编造审稿人身份，不用冒号或破折号做常规句式连接，可保留公式/ID/原文必要符号。各自完整报告独立冻结，不得读取或引用其他报告。
报告共同骨架依次为Overall assessment、Who would be interested、Major strengths、Major Concerns、Minor Comments、Technical failings、Assessment against Nature-style criteria、Recommendation posture。各Major字段为Concern ID、Severity、Blocking、Axis、Claim pointer、Evidence pointer、Concern、Why it matters、Resolution test；Minor为Concern ID、Severity、Axis、Affected element、Evidence pointer、Issue、Required correction。
完成后只写自己的报告及私有coverage/ledger，不能改动packet。没有确证的疑问要降低语气。将报告写入指定reviews/R#.md，完成后计算SHA256并报告；此后不得改写。'''
(PACK/'common_rules.md').write_text(rules,encoding='utf-8')
emphases={'R1':'模型、符号单位、离散化、优化可行性和条件性稳定分析的技术连贯性。仍独立覆盖五轴及全文。','R2':'仿真设计、对照公平性、统计配对与聚合口径、实验到结论的推断。仍独立覆盖五轴及全文。','R3':'贡献定位、正文论证与工程解释、结构可读性和可复现报告完整度。仍独立覆盖五轴及全文。'}
(ROOT/'emphasis_briefs_frozen.json').write_text(json.dumps(emphases,ensure_ascii=False,indent=2),encoding='utf-8')
shutil.copy2(Path(r'C:/Users/xuan1/.codex/skills/nature-reviewer/references/editorial criteria and processes.md'),PACK/'editorial_criteria.md')
manifest={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in PACK.iterdir() if p.is_file()}
(ROOT/'packet_sha256.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'root':str(ROOT),'source_sha256':manifest['manuscript.docx'],'paragraphs':pi,'tables':ti,'equations':len(d._element.xpath('.//m:oMath'))},ensure_ascii=False))
