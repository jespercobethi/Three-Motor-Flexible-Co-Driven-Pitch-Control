from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree
from pypdf import PdfReader
import json, shutil, re

ROOT=Path(__file__).resolve().parent.parent
OUT=ROOT/'deliverables'
STEM='三电机共同叶片变桨协调控制论文_20261009'
MD=OUT/(STEM+'.md');DOCX=OUT/(STEM+'.docx')
PDF=ROOT/'phase7_format/full_render/manuscript.pdf'
PAGES=ROOT/'phase7_format/full_render/final_pages'
AUTH=Path('D:/Three motors journal/results/s7_reproduce_20261008_122133_202')
PROJECT=Path('D:/Three motors journal')
SNAP=ROOT/'source_snapshot/evidence';SNAP.mkdir(parents=True,exist_ok=True)
def digest(p):return sha256(p.read_bytes()).hexdigest()
def save_json(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2),encoding='utf-8')

evidence=[]
def preserve(src,rel):
    target=SNAP/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
    a=digest(src);b=digest(target)
    if a!=b:raise ValueError('Source snapshot mismatch '+str(src))
    evidence.append({'source':str(src),'snapshot':str(target),'bytes':src.stat().st_size,'sha256':a})

for src in (AUTH/'paper').rglob('*.csv'):preserve(src,Path('authority_paper')/src.relative_to(AUTH/'paper'))
for name in ('rebuilt_paired_metrics.csv','metadata.json','source_manifest_before.csv','source_manifest_after.csv','source_snapshot.zip','replay_checks.csv','tests.csv','SUCCESS.txt','run.log'):
    preserve(AUTH/name,Path('authority_run')/name)
for rel in ('results/s5_review_20260929_214704_711/failure_analysis.csv','results/s5_review_20260929_214704_711/extended_metrics.csv','results/s5_review_20260929_214704_711/metadata.json','results/capacity_stress_20260929_213700_481/metrics.csv','results/s7_tests_20261008_115752_931/metadata.json','results/s7_tests_20261008_115752_931/tests.csv','docs/parameter_final_table.md','docs/phase70_report.md','docs/correction_completion_20261008.md'):
    preserve(PROJECT/rel,Path('other_frozen_material')/rel)
save_json(ROOT/'phase7_format/consumed_sources.json',evidence)

old=['s5r_20260930_165438_315','s6_formal_20260930_172819_449','s6_observer_pi_full_20261001_124335_395','s95_pi_lowerbound_full_20261002_141721_894','s96_pure_feedforward_full_20261007_175401_272']
source_state={'checked_date':'2026-10-09','adopted_authority':str(AUTH),'adopted_authority_exists':AUTH.is_dir(),'historical_source_directories':[{'name':n,'current_exists':(PROJECT/'results'/n).is_dir()}for n in old],'not_rerun':True,'source_mat_reverified':False,'current_copies_scope':'existing exported evidence, not recovery of missing original runs'}
save_json(ROOT/'phase7_format/source_state.json',source_state)

with ZipFile(DOCX) as z:
    xml=etree.fromstring(z.read('word/document.xml'))
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}
    equations=xml.findall('.//m:oMath',ns);drawings=xml.findall('.//wp:inline',ns)
    rawtext=''.join(xml.itertext())
    assert len(equations)==22 and len(drawings)==5
    assert not any(token in rawtext for token in ('turn0search','[TODO]','[PLACEHOLDER]'))
    assert len(xml.findall('.//w:tbl',ns))==29
    embedded_images=[n for n in z.namelist() if n.startswith('word/media/')]
    assert len(embedded_images)==5

reader=PdfReader(PDF);page_count=len(reader.pages)
page_files=sorted(PAGES.glob('page-*.png'))
assert page_count==17 and len(page_files)==17
text=MD.read_text(encoding='utf-8')
numbers=re.findall(r'\\tag\{(\d+)\}',text)
assert [int(n)for n in numbers]==list(range(1,23))
refs=text.split('## 参考文献',1)[1].split('## 附录',1)[0]
assert re.findall(r'^\[(\d+)\]',refs,re.M)==[str(i)for i in range(1,8)]
for rel in re.findall(r'!\[[^]]*\]\(([^)]+)\)',text):assert(OUT/rel).is_file()

page_notes={1:'双语题名、中文摘要、216词英文摘要与关键词，无标题边框残留',2:'引言引用顺序与公式1',3:'结构图、力矩定义与14状态公式2',4:'完整表1与信息流图，表格不跨页',5:'动量重构、ESO及参考治理公式3至7',6:'公式8分行后编号可见，能力集合与矩阵10至11',7:'预测输出、QP与PI和纯前馈公式12至16',8:'限定分析与公式17至19，训练代价完整可读',9:'工况、完整表2、指标定义引入',10:'完整指标公式20、失败与统计范围',11:'完整表3、主区间图与主要结果',12:'四类完整轨迹图和反例讨论',13:'完整表4至5、全部40组图形、纯前馈讨论',14:'补充比较、完整表6、耗时与历史不利结果',15:'完整局限与结论，假设和统计边界保留',16:'完整七条参考文献、来源缺失说明与证据表',17:'文献访问边界、本地电流环21至22、窗口说明与AI辅助范围'}
qa={'date':'2026-10-09','markdown_sha256':digest(MD),'docx_sha256':digest(DOCX),'render_pdf_sha256':digest(PDF),'render_engine':'installed WPS kwps.Application ExportAsFixedFormat, offline','canonical_documents_renderer':'attempted on probe; unavailable because soffice.exe missing; Windows temp cleanup also returned WinError 5','alternative_render':'WPS export succeeded for probe and final; Poppler 150dpi page PNGs inspected at original resolution','final_pages':page_count,'visually_inspected_pages':list(range(1,18)),'inspection_status':'all inspected; no observed clipping, overlap, missing glyphs, detached table headers or equation-number truncation','equations_native_omml':22,'figures_embedded':5,'body_data_tables':6,'appendix_source_tables':1,'font_design':'宋体 Chinese, Times New Roman Latin, Cambria Math equations; A4 single column','pages':[{'page':i,'png':str(p),'sha256':digest(p),'status':'visually_checked','note':page_notes[i]}for i,p in enumerate(page_files,1)],'scope_limits':['pagination is verified in WPS, not a separate Microsoft Word run','missing old run directories and unresolved physical electrical conventions remain disclosed','no independent peer review, canonical ARS full-run certificate or complete retraction screening is claimed'],'meaningful_repairs':['caption matching restricted to actual captions','data tables kept together with captions','equations8/19 broken into readable rows','built-in title border residue removed','English subtitle italic residue removed','2019 platform description aligned with abstract'],'no_simulation_rerun':True}
save_json(ROOT/'phase7_format/layout_verification.json',qa)

readme='''完整论文交付说明

简体中文正文第1至7章约9516个汉字；英文摘要216词。中英文摘要、参考文献及复现附录另计。
Word包含22个可编辑的原生公式、5幅图及6张正文表，另有1张附录来源表。已通过本机WPS导出17页并用本地Poppler逐页核验。
Markdown的5幅图位于同目录figures文件夹，移动或解压时请保留相对路径。
未重跑仿真或bootstrap。假设、反例和统计边界保留。
旧4套原始运行目录及原选参目录当前缺失；本次依据现存权威CSV、逐样本指标和归档代码核对，未宣称重新核验旧MAT。详见稿件附录。
完整引用与数字定位、缩写报告及逐页核验记录保存在交付目录上一级的phase5_citations、phase4_draft、phase5_abstract及phase7_format下。
本稿采用通用工程期刊体例，未指定具体期刊，未投稿。
'''
(OUT/'交付说明.txt').write_text(readme,encoding='utf-8')

summary='''# 交付核验记录

最终完整稿已完成。正文第1至7章为9516个汉字，英文摘要216词，编号引用7条；原生可编辑公式22个，图5幅，正文表6张，附录来源表1张。

引用报告确认首次顺序1–7、无孤立项、题录与DOI一致；2019平台表述已收窄至官方摘要的“永磁电机”。来源访问深度分别保存，未声称通读全部全文或完整撤稿筛查。

数值报告共225项定位：200项现存数值、13项归档参数/种子及6项历史记录一致；5项旧原始来源不可核，1项物理电参数约定未闭合。未发现显示舍入、差值符号、区间或分母不一致，未运行仿真、选参、bootstrap或统计估计重算。

正文及两个摘要的ARS缩写检查完整覆盖，最终无提示。正文对数学向量/乘积VQ、BU、BvU及冻结图形标签FF使用有说明的允许列表，未把这四项作为技术缩写定义。

Word先用原生公式试件验证，再渲染完整稿。documents/render_docx.py因缺少soffice.exe不可用，另遇临时目录清理WinError 5；没有将失败当作通过。既有WPS离线导出路径实际可用；首次完整稿导出因未建输出目录失败，补齐目录后成功。最终17页由本地Poppler生成150dpi PNG，全部按原始分辨率查看。先前表头跨页、长公式编号空间及标题边框问题已修正，最终未观察到裁切、重叠、缺字或破表。

核验范围为WPS的实际排版，不声称另行运行了Microsoft Word。页图和PDF为内部核验材料，交付包不包含这些中间文件。

源运行目录缺失的现状已写入论文附录，现存CSV与归档代码另保存字节一致的写作快照及SHA-256。此快照不能替代缺失的旧原始MAT。原稿副本保存，D盘原工程未修改。

执行为academic-paper跨会话写作接续，论证/正文/摘要/引用/格式按各阶段范围完成；使用共享上下文机器核查，没有虚构作者批准、论文盲评、跨模型评审、完整ARS full验证或规范Material Passport/run ledger。
'''
(ROOT/'phase7_format/DELIVERY_QA.md').write_text(summary,encoding='utf-8')

bundle=ROOT/'论文完整交付包_20261009.zip'
with ZipFile(bundle,'w',ZIP_DEFLATED)as z:
    for file in sorted(OUT.rglob('*')):
        if file.is_file():z.write(file,file.relative_to(OUT))
manifest={'final_outputs':[{'path':str(p),'bytes':p.stat().st_size,'sha256':digest(p)}for p in (MD,DOCX,bundle)],'source_snapshot_count':len(evidence),'source_snapshot_matches':True,'final_layout_pages':17,'verification_reports':['phase5_citations/final_citation_audit.md','phase7_format/numeric_evidence_audit.md','phase7_format/layout_verification.json','phase7_format/DELIVERY_QA.md'],'delivery_complete':True}
save_json(ROOT/'delivery_manifest.json',manifest)
print(json.dumps(manifest,ensure_ascii=False))
