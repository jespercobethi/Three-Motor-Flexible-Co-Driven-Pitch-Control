from tces_20261020_inventory import ROOT,TARGET,SOURCE,TEMPLATE,RULE,sh
from tces_20261020_build import OUT
from pathlib import Path
import json,shutil,zipfile,hashlib

def main():
    frozen=json.loads((ROOT/'reviews/冻结清单.json').read_text(encoding='utf8'))
    for row in frozen:
        assert sh(Path(row['md']))==row['md_sha256'] and sh(Path(row['json']))==row['json_sha256']
    production=json.loads((ROOT/'审后排版小修记录.json').read_text(encoding='utf8'))
    assert sh(OUT)==production['final_sha256']
    audit=json.loads((ROOT/'审后独立一致性审计.json').read_text(encoding='utf8'))
    reports=[json.loads((ROOT/'reviews'/f'R{i}.json').read_text(encoding='utf8')) for i in (1,2,3)]
    majors=[x for r in reports for x in r['major_concerns']]
    minors=[x for r in reports for x in r['minor_comments']]
    assert len(majors)==7 and all(x['blocking'] is False for x in majors)
    synthesis='''# 综合评估

Cross-review synthesis (post-review; not shown to reviewers)

## 评审对象与版本

三份报告在不同上下文独立完成，所见同一不可变稿件包共有53项文件，评审重点在生成前固定。报告冻结后另行开展一致性审计和综合，没有向评审回传，也没有重写原报告。本评估使用《电工技术学报》的专业读者和创新性要求校准五轴，属于模拟投稿前评审，不代表编辑部决定。

三位针对排版快照审阅。交付版随后只校正计时旧表号、图6线型说明范围、三线表边框及作者简介短线。科学数据、公式和图片不变。报告中这些原版问题的状态在此更新，不宣称三位已经复审交付版。

## 共识优势

三位认可同叶片柔性共驱中指令可行与实际支路按比例出力的区分。14状态对象、支路转矩重构及终点预测的组合目标明确，同外环配对与独立纯前馈比较有助于区分架构收益和分配层收益。现有表图支持所设参数和四工况内的平均协调改善。跨零的角度区间、主从PI比较及峰值代价均得到保留。图1、图2和双份摘要改善了专业读者的理解路径。

## 共识Blocking

无。原7项Major全部为Blocking No，保留原判。未发现足以否定有限平均协调收益的已证实数学错误，不等于当前证据已足以直接投稿，也不表示科学问题仅剩文字润色。

## 其他共识Major

| 综合键 | 独立来源与等级 | 需要解决的事项 |
| --- | --- | --- |
| C1 相对重构误差与预测传播 | R1-M1、R2-M3、R3-M2，均Major，Blocking No | 给出进入目标的Dρe总体及分工况诊断、30 ms传播或终点预测误差。若日志不足，机制解释保持为待验证解释。1851.877与800.742属于不同RMS，不能按大小直接判可靠或失效。 |
| C2 PI扫描现象的可读呈现和解释 | R2-M3、R3-M1为Major，R1-m1为Minor | 原始候选和训练CSV已经提供且批内选参可复算，应在文中或可读附件呈现代价分量、失败数及近邻差距。两批独立训练的条件须保留，不解释成同样本扩大网格，也不把零增益选择推广为反馈无效。 |

C2存在严重度差异，综合不修改原报告等级。它不是“缺少候选CSV”的问题；缺口在正文论证与可读结果展示。可利用既有材料解决相当部分内容，无须先运行新仿真。

## 单份Major及真正分歧

R1-M2单独将完整测试逐轨迹指标、配置、代码和统计入口的复核链列为Major。另两位在评估边界说明未重算区间，不增加该项的Major共识票数。包内材料不足以独立重算主置信区间、异常分母和计时来源，也不能据此认定作者未保存这些材料。

R2-M1独立要求核验近期[5至7]及近邻工作的差异，区分问题设计、模块采用和新增组合。这是原创性定位的主要关注，所引论文全文未在本包核验，不能据题名断言现有定位错误。R2-M2另要求说明按上报比例协调在跟踪、峰值和计算代价折中下的选择理由，不要求由本文证明寿命、实机安全或硬实时性。这两项均保留为单份Major。

## 一致性审计

A02的显示数值算术相容，800.742−1196.603=−395.861 N·m，对应33.08%；四工况等权差值与总均值在舍入范围相容。A03从96条既有训练记录复算24个候选代价，原两批胜出点与selection.csv一致。原批16条为有限物理越限标志，低增益批0条，两轮种子无交集。该审计没有运行新仿真或bootstrap，也没有复算缺失测试数据的任何置信区间。它部分支持PI选参追溯，不替代C1或R1-M2。

A07至A09确认三处局部格式或图注问题，交付版已作对应小修。计时原始批次和硬件来源仍需核对；改正表号不能关闭计时证据缺口。六处作者补证/核对提示仍保留，不当作已经完成的结果。E2、E3不因标记存在而自动升级为本轮必须新增的全部试验。

## Minor清单及交付状态

- R1-m2、R2-m1、R3-m4的旧表号已改为表6，未完成作者任务和计时核对仍未关闭。
- R3-m3的首末行边线覆盖冲突已修复，重新导出逐表确认完整三线，原数据与行列不变。
- R3-m2中图6的静态/动态线型说明已限定至(b)、(c)。图5可在下一轮原始绘图工程中增加实际/目标线型键，本轮图像载荷保持。
- R3-m1建议集中说明各对照版本的预测项、变化惩罚、反馈和反算状态，可优先压缩整合现有2.4及3.1文字，避免因新增正文表而扩大篇幅。
- R1-m1的候选代价和失败数呈现仍待整理，其Minor等级不因综合归并而改变。

## 投稿准备与风险边界

综合建议为实质修改后再评估。优先处理C1、把已有PI扫描整理成可读证据、补最小逐配对复核材料，并核查近期工作的原创性映射与工程取舍。稿件已具有领域内继续完善的价值，当前尚不能给出录用概率或保证可直接投稿。

按用户MD制作的具名DOCX符合本轮格式核查范围；官网公开指南的匿名Word上传属于后续步骤。现有5个关键词与16条参考文献满足两份来源的数量范围。实际上传格式应按投稿系统当时栏位核对。[官网投稿指南](https://dgjsxb.ces-transaction.com/CN/column/column107.shtml)

Risk / unsupported claims

现有证据支持假设工况下的联合方案平均协调收益，不能拆成每个子项已经独立有效。跨零区间不能证明跟踪等效，也未确认对主从PI的平均协调优势。桌面求解P95不能替代完整嵌入式最坏执行时间；没有建立实物寿命、安全或整机容错收益。近期文献优先权和缺失测试区间仍不可独立判定。这些是证据适用边界，不是要求为本轮仿真稿机械补齐全部实物试验。
'''
    (ROOT/'综合评估_电工技术学报_20261020.md').write_text(synthesis,encoding='utf8')
    synthesis_json={
      'date':'2026-10-20','journal':'电工技术学报','reviewed_sha256':production['reviewed_sha256'],'final_sha256':production['final_sha256'],
      'consensus_blocking':[],
      'consensus_major':[{'key':'C1','sources':['R1-M1','R2-M3','R3-M2'],'status':'open'},
                         {'key':'C2','sources':['R2-M3','R3-M1'],'supporting_minor':['R1-m1'],'status':'existing records verified, manuscript presentation and interpretation open'}],
      'single_reviewer_major':['R1-M2','R2-M1','R2-M2'],
      'minor_status':{'R1-m1':'open; records exist','R1-m2':'table reference corrected, substantive tasks retained','R2-m1':'table reference corrected, substantive tasks retained','R3-m1':'open','R3-m2':'figure6 caption corrected, figure5 key open','R3-m3':'closed by production border correction','R3-m4':'table number corrected, timing provenance open'},
      'all_original_major_flags':[{'id':x['id'],'severity':x['severity'],'blocking':x['blocking']} for x in majors],
      'audit_is_not_reviewer_consensus':True,'recommendation':'实质修改后再评估','new_simulations':0,'new_bootstraps':0}
    (ROOT/'综合评估_电工技术学报_20261020.json').write_text(json.dumps(synthesis_json,ensure_ascii=False,indent=2),encoding='utf8')
    setup=f'''# 《电工技术学报》三份独立审阅与综合评估

## Review setup

本轮使用 nature-reviewer 技能。评审范围为按用户 gpt (1).md 重新编排的完整论文、十页Word导出预览、六图六表、数学对象及同一冻结控制/PI训练证据包。三份报告分别在隔离上下文完成，预分配重点在评审开始前确定，没有虚构评审人身份，也没有互相提供意见或共享问题清单。

R1侧重技术推导与对照设计，R2侧重原创性与专业意义，R3侧重可读性和期刊适配，三位都评价全部五轴。原报告冻结后才开展独立审计和综合，以下按原文收录，重复及分歧保留。

审阅DOCX哈希为 `{production['reviewed_sha256']}`。交付DOCX哈希为 `{production['final_sha256']}`。交付版仅作四项审后局部排版/说明修正，见综合与“审后排版小修记录.json”；不称三位已复审交付版。

核心主张为在假设参数与所设工况内降低实际支路转矩相对上报能力比例的平均偏差。可见材料不包括完整测试逐组指标及全部被引文献全文，本轮没有重新运行仿真或bootstrap，不能独立复算这些测试区间或判定引用优先权。本文件是模拟审阅，不是编辑决定。
'''
    chunks=[setup]
    for i in (1,2,3):
        chunks.append(f'\n\n---\n\n## Reviewer {i} 原冻结报告\n\n'+(ROOT/'reviews'/f'R{i}.md').read_text(encoding='utf8'))
    chunks.append('\n\n---\n\n'+synthesis)
    report=ROOT/'电工技术学报_三份独立审阅与综合评估_20261020.md'
    report.write_text('\n'.join(chunks),encoding='utf8')
    ledger=f'''# 模板编排说明与保护核查

本轮使用最新《电工电能新技术》文字修订稿作为内容母稿，输出一份《电工技术学报》新格式稿。输入原件和本地模板未改动，新文件位于用户指定文件夹内。

## 实际版面

A4纵向，版心约17.2 cm×24.6 cm。首页题录、中英文短摘要单栏，正文与文献作者简介双栏，栏距约0.72 cm；文末另起一页单栏长英文摘要。正文、单位、摘要及二级标题基准10 pt，中文正文宋体、西文及数字Times New Roman，二级标题中文黑体常规、数字英文加粗。一级章标题12 pt黑体，段前后各8 pt。中文题名24 pt黑体，英文题名14 pt TNR粗体。

实际Word 2016导出为10页，文末长摘要严格1页。中文摘要329字，英文短摘要175词，长摘要692词、4个自然段。摘要只归纳原有方法与结果，没有新增实验事实。中文关键词空格分隔，英文逗号分隔，均5个。

图1至图6原像素载荷保留，统一7.7 cm单栏宽，按比例缩放。为减少分页空洞，按首次引用后的浮动排图原则重新安放图5和图6，图题及长图注完整绑定；图6与结论同处第8页。没有生成或删改仿真曲线。

六个数据表保留原数据、行列及合并关系，固定单栏宽约7.95 cm。表头9 pt黑体/TNR，英文和数字加粗，表身及表内数学符号7.5 pt。统一了顶线、表头线及底线，取消竖线和内部横网格；首行与末行不再以nil覆盖表级边框。每表保持整体，P95/ms不拆单位。

公式主体10 pt，保留全部247个原OMML数学对象的符号及语义树，20条编号式使用全角括号。长式(8)、(10)编号用同段续行右对齐，避免越栏及跨页孤立。仅改变字体、展示包装和空尾行，不改变数学定义、矩阵结构或统计数值。原六图图像SHA-256一致，18处正文文献标引仍为红色、上标及Times New Roman。

参考文献集中第9页并平衡双栏，作者简介移至其后，姓名楷体_GB2312，使用作者已明确提供的性别、在读身份、方向和邮箱。没有按模板补造第二作者、通信作者身份、基金、收改稿日期或责任编辑姓名。需作者/编辑部提供的信息另行核对，页眉卷期日期为出版编排占位，不作为已发表信息。

## 留白处理及保留项

修复了旧连续分节、过度字符间距、图题/表题分页绑定及长公式尾行造成的空洞。文末使用连续分栏边界与长摘要题名分页组合，保持3节并使长摘要独占下一页；参考文献单独收拢以平衡最后两页。没有空白页，没有仅剩关键词或短尾段的孤立页面，也没有缩小正文10 pt来压页。正文收尾、文献末尾保留自然余白，未用空段或无关文字填满。

原六处作者补证/计时核对提示仍保留，它们不代表已完成的分析。旧计时标记中的表7已按当前编号改为表6。图6注释的静态/动态线型说明已限定至(b)、(c)。图5实际/目标线型键及方法版本说明仍为审阅建议，未冒称全部Minor已经解决。

## 校验和评审版本

审阅快照SHA-256 `{production['reviewed_sha256']}`。

交付稿SHA-256 `{production['final_sha256']}`。

母稿内容原有190个正文/图注/文献段落在空白、作者姓氏大小写、公式括号、旧表号及图6局部限定说明归一化后逐一对应，图块顺序仅按排版移动。六图像素、六表数据结构、247个数学语义树均经过程序对比；实际Word导出后逐页目视核查。审后局部修正的数学对象和图片XML与评审快照还保持逐字节规范化一致。

MiniMax CLI因本机缺.NET SDK未运行，沿用此前获授权的python-docx/OpenXML与本机Word2016流程。任务XSD投影和结构/内容检查通过，这不冒称完整ECMA模式认证。内部PDF和PNG只作QA，未作为论文交付物。

三份独立审阅和一份综合均已完成，原独立报告未改写。审后四项小修另有记录。原始报告、完整不可变审阅包、逐页预览和源文件哈希保留在本目录；审阅和投稿准备的实质待办见综合评估。

## 投稿阶段

用户MD为本次格式规则，官网公开指南另写匿名Word(*.doc)、5个以内关键词及15条以上参考文献。当前具名格式稿不是已提交稿，实际匿名和上传格式按系统当时要求另行处理。没有执行任何投稿或对外发送。
'''
    note=ROOT/'模板编排说明与保护核查_20261020.md';note.write_text(ledger,encoding='utf8')
    # Mark the final post-review PNG inspection, including unchanged pages already viewed.
    (ROOT/'qa_post_review/最终逐页核查.md').write_text('''# 最终逐页核查

最终10页均已检查。第1、3、4页与此前已逐页检视版本的PNG哈希相同；其余第2、5、6、7、8、9、10页重新在100 dpi查看。表1至表6已清楚呈现三线，图5和图6的长注未拆散，图6图注范围、表6引用和作者简介短线修正可见。公式及图表无裁切、叠压，末页四段长摘要与关键词完整单页。正文与文献收尾留白属于自然结束，未再出现孤立尾行页。

Word缓存页数不作为版面依据，实际PDF为10页。文件仍含六处作者补证或计时核对提示，当前不称无待办投稿终稿。
''',encoding='utf8')
    scripts=ROOT/'scripts';scripts.mkdir(exist_ok=True)
    for p in Path(__file__).parent.glob('tces_20261020_*.py'):shutil.copy2(p,scripts/p.name)
    tools=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015/tools')
    for name in ('export_word2016_pdf.ps1','render_pdf_qa.py'):shutil.copy2(tools/name,scripts/name)
    nav=TARGET/'文件导航_20261020.md'
    assert not nav.exists(),'Review existing navigation before replacing it'
    nav.write_text(f'''# 电工技术学报最新编排稿

- [新模板编排稿](<{OUT.as_posix()}>)
- [三份独立审阅与综合评估](<{report.as_posix()}>)
- [编排说明与保护核查](<{note.as_posix()}>)

原20261013稿件保留。新稿为最新内容按gpt (1).md编排的20261020版本，实际10页，含独立1页英文长摘要。审阅建议和作者补证项目详见报告。
''',encoding='utf8')
    # Archive final requested outputs, original reviews and reproducibility notes, excluding QA media.
    files=[OUT,report,note,ROOT/'综合评估_电工技术学报_20261020.md',ROOT/'综合评估_电工技术学报_20261020.json',
           ROOT/'审后独立一致性审计.md',ROOT/'审后独立一致性审计.json',ROOT/'审后排版小修记录.json',
           ROOT/'最终排版保护核查.json',ROOT/'build_verification.json',ROOT/'artifact.md',ROOT/'reviewer_briefs.json',
           ROOT/'task-format-gate.xml',ROOT/'task-format-gate.xsd',ROOT/'sources/gpt (1).md',ROOT/'qa_post_review/最终逐页核查.md']
    files+=list((ROOT/'reviews').glob('*'))+list(scripts.glob('*'))
    files+=[p for p in (ROOT/'review_packet/PI_training').rglob('*') if p.is_file()]
    records=[{'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':sh(p)} for p in files]
    (ROOT/'交付清单_20261020.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
    files.append(ROOT/'交付清单_20261020.json')
    zpath=ROOT/'电工技术学报_编排与独立审阅交付包_20261020.zip'
    with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED) as z:
        for p in files:z.write(p,p.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(zpath) as z:
        assert z.testzip() is None
        for r in records:assert hashlib.sha256(z.read(r['path'])).hexdigest()==r['sha256']
    (ROOT/'交付核查结果.json').write_text(json.dumps({'final_docx_sha256':sh(OUT),'report':str(report),'zip':str(zpath),'zip_sha256':sh(zpath),'zip_bytes':zpath.stat().st_size,'raw_review_hashes_unchanged':True,'new_simulations':0,'new_bootstraps':0,'actual_pages':10},ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'docx':str(OUT),'report':str(report),'zip':str(zpath),'zip_bytes':zpath.stat().st_size},ensure_ascii=True))

if __name__=='__main__':main()
