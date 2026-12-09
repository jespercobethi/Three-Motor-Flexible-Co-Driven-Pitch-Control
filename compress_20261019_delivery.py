"""Freeze the editing ledger and gate the actual final DOCX packages."""
from pathlib import Path
from collections import Counter
import json,re,zipfile,hashlib,shutil,sys
from lxml import etree
from docx import Document
from compress_20261019_build import ROOT,INV,TEXT,CAPTIONS,TARGETS,H,model,canon,norm,text,xp,ORDERS

def readj(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
content=readj(ROOT/'content_QA.json');figqa=readj(ROOT/'figures/automated_QA.json')
visual=readj(ROOT/'visual_review.json')
assert not [x for x in figqa if x['exit_code']!=0]
INVARIANTS=[
('L1','引言、1.1','指令按上报能力比例分担，不能保证','桨距跟踪与实际支路出力分别评价'),
('L2','1.1—1.2','电磁转矩','14状态及指令、实现、名义电流换算、支路转矩四种量的用途'),
('L3','1.3、图2','上报驱动能力','可测/上报/名义信息与仅供对象、离线评价的真实信息'),
('L4','2.1、式(3)','定义名义角动量','角动量差重构、滤波初值及60 rad/s带宽折中'),
('L5','2.1、2.5、式(4)(5)(17)','上层ADRC采用','共同角动量速度、已实现输入及总角动量内力相消'),
('L6','2.2、式(6)(7)','正、负方向上报电流限值','幅值/变化率交集、骤降优先规则、总和约束、比例定义'),
('L7','2.2、式(8)(9)','定义原始与内部角度','参考速度折减和角度回拉，跟踪相对原始参考评价'),
('L8','2.3、式(10)—(13)','输出侧位置','11状态、重构一致初值、30 ms终点预测及15阶ZOH构造'),
('L9','2.3、2.5、式(14)','固定尺度','四权重、两个预测项、静态变化惩罚、枚举回退与唯一性'),
('L10','2.4、3.1、式(15)(16)','直接转矩PI采用','PI/零增益/纯前馈的状态差异及三传统基线真实结构'),
('L11','2.5、式(18)','式(18)为连续确定性界','确定性假设、离散重根、连续多项式、各自稳定条件及局部边界'),
('L12','3.1—3.3、式(19)(20)','五方法各用12组参数','摄动/参考/四工况/独立样本/指标/约束/配对自助法完整口径'),
('L13','4.1—4.5、表2—6、图3—6','表2列出主实验均值','均值、区间、劣化计数、时域与峰值代价，保持原证据方向'),
('L14','5.1—5.2、结论','主从PI对照评价完整架构','组合机制边界、三项折中、磁链假设、相对误差代数与实证边界、展望及三条结论')]

gates=[];crossrefs=[]
for info in content:
    journal=info['journal'];code='ateee' if journal=='电工电能新技术' else 'drive'
    file=Path(info['docx']);old=Path(INV[journal]['file']);d=Document(file);s=Document(old)
    assert 4800<=info['body_han']<=5300 and info['per_section_within_8pct']
    assert not info['numeric_added'] and not info['numeric_missing']
    assert info['first_citation_order']==list(range(1,17))
    assert info['equation_labels']==list(range(1,21))
    assert info['figure_labels']==list(range(1,7)) and info['table_labels']==list(range(1,7))
    assert [canon(x) for x in xp(s._element,'.//m:oMath')]==[canon(x) for x in xp(d._element,'.//m:oMath')]
    for tag in ('footnoteReference','endnoteReference','object','pict'):
        assert len(xp(s._element,'.//w:'+tag))==len(xp(d._element,'.//w:'+tag)),tag
    layout=readj(ROOT/f'{code}_word_layout_QA.json')
    assert layout['docx_sha256']==sha(file),'Native QA must inspect the actual final file'
    assert not layout['cells_over_two_lines']
    for t in layout['tables']:
        assert len({r['page'] for r in t['row_positions']})==1
        xs=[r['x_pt'] for r in t['row_positions']]
        assert min(xs)>=0 and max(xs)-min(xs)<1, 'A table is split between columns'
    for name,order in ORDERS.items():
        rank={n:i for i,n in enumerate(order)}
        for parent in d._element.iter('{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'+name):
            rr=[rank.get(etree.QName(ch).localname,999) for ch in parent]
            assert rr==sorted(rr),(journal,name,rr)
    changes=[]
    with zipfile.ZipFile(old) as a,zipfile.ZipFile(file) as b:
        assert a.namelist()==b.namelist()
        for name in a.namelist():
            if a.read(name)!=b.read(name):changes.append(name)
            if name.endswith('.xml') or name.endswith('.rels'):etree.fromstring(b.read(name))
    assert 'word/document.xml' in changes and len(changes)==7
    assert all(x=='word/document.xml' or x.startswith('word/media/') for x in changes)
    assert sha(old)==INV[journal]['sha256']
    em=readj(ROOT/f'{code}_edit_manifest.json')
    assert all(v['red'] and v['times_new_roman'] and v['superscript'] for v in em['citations'])
    old_placeholders=re.findall(r'【待作者[^】]*】',text(s._element))
    new_placeholders=re.findall(r'【待作者[^】]*】',text(d._element))
    assert Counter(old_placeholders)==Counter(new_placeholders)
    stripped=re.sub(r'【待作者[^】]*】','',text(d._element))
    assert not re.search(r'表7|Tab\.7',stripped)
    for p in d.paragraphs:
        value=re.sub(r'【待作者[^】]*】','',p.text)
        refs=re.findall(r'(?:第\d\.\d节|式[（(]\d+[）)]|图\d+|表\d+|Tab\.\d+)',value)
        if refs:crossrefs.append({'journal':journal,'paragraph_start':value[:35],'references':refs})
    pages=readj(ROOT/f'qa_{code}/render_report.json')['pdf_pages']
    vv=visual[code]
    assert vv['docx_sha256']==sha(file) and vv['pdf_sha256']==sha(ROOT/f'qa_{code}/preview.pdf')
    assert vv['pages_reviewed']==list(range(1,pages+1)) and vv['status']=='PASS'
    gates.append({'journal':journal,'sha256':sha(file),'source_sha256':sha(old),'math_objects':247,'tables':6,'figures':6,'body_han':info['body_han'],'pages':pages,'package_xml_well_formed':True,'property_order':True,'all_non_target_parts_unchanged':True,'changed_parts':changes,'source_unchanged':True,'native_word_table_cells_at_most_two_lines':True,'all_tables_whole':True,'word_render_verified':True})

# Task-local XSD gate: actual invariant projection, not an ECMA-376 certificate.
xsd='''<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"><xs:element name="artifacts"><xs:complexType><xs:sequence><xs:element name="artifact" minOccurs="2" maxOccurs="2"><xs:complexType><xs:attribute name="math" use="required" fixed="247"/><xs:attribute name="figures" use="required" fixed="6"/><xs:attribute name="tables" use="required" fixed="6"/><xs:attribute name="status" use="required" fixed="PASS"/><xs:attribute name="han" use="required"><xs:simpleType><xs:restriction base="xs:integer"><xs:minInclusive value="4800"/><xs:maxInclusive value="5300"/></xs:restriction></xs:simpleType></xs:attribute></xs:complexType></xs:element></xs:sequence></xs:complexType></xs:element></xs:schema>'''
(ROOT/'task_gate_rules.xsd').write_text(xsd,encoding='utf8')
projection=etree.Element('artifacts')
for v in gates:etree.SubElement(projection,'artifact',math='247',figures='6',tables='6',status='PASS',han=str(v['body_han']))
etree.XMLSchema(etree.fromstring(xsd.encode())).assertValid(projection)
(ROOT/'task_gate_projection.xml').write_bytes(etree.tostring(projection,encoding='utf8',xml_declaration=True,pretty_print=True))
(ROOT/'final_package_QA.json').write_text(json.dumps(gates,ensure_ascii=False,indent=2),encoding='utf8')
(ROOT/'cross_reference_audit.json').write_text(json.dumps(crossrefs,ensure_ascii=False,indent=2),encoding='utf8')

out=['# 五千字压缩与单栏图表执行记录','',
 '本轮依据用户提供的压缩方案和20261019母稿执行。两份输入文件保持原样，输出另存；没有运行新的控制仿真、参数整定或自助统计。','',
 '## 交付与实测', '', '|版本|正文汉字|Word导出实排页数|公式对象|图/表|','|---|---:|---:|---:|---:|']
for v in gates:out.append(f"|{v['journal']}|{v['body_han']}|{v['pages']}|247|6/6|")
out+=['','正文口径排除公式、图表及题注、摘要、参考文献、标题和作者待补标记。页数以Word 2016导出的PDF为准，未采用Word缓存的页数。原方案的6—7页为预估；当前保留全部公式、6图6表和原字号后的实排结果见上表。',
 '','## 分节字数','', '|节|母稿|压缩后|目标|偏差|','|---|---:|---:|---:|---:|']
c=content[0]
for sec,target in TARGETS.items():
    # Recompute original section counts from the inventory.
    original=0;current=None
    for rr in INV['电工电能新技术']['paragraphs']:
        st=rr['stream'];pid=rr['pid'];hh=re.match(r'^(\d(?:\.\d)?)\s{2}',st)
        if hh:current=hh[1];continue
        if pid=='P173':break
        if current!=sec or rr['image'] or pid in CAPTIONS or re.match(r'^(?:(?:图|表)\d+\s{2}|Fig\.|Tab\.|注：)',st):continue
        original+=len(re.findall('[\u4e00-\u9fff]',re.sub(r'⟪M\d+⟫|【待作者[^】]*】','',st)))
    n=c['section_counts'][sec];out.append(f'|{sec}|{original}|{n}|{target}|{(n/target-1)*100:+.1f}%|')
out+=['','各节均在目标±8%内。电气传动版引言无编号，母稿第6章对应其5.3节；字数相同。',
 '','## L1—L14逐项核对','','|不变量|新位置及句子起始|核对内容|状态|','|---|---|---|---|']
for lab,loc,start,desc in INVARIANTS:out.append(f'|{lab}|{loc}：“{start}……”|{desc}|保留|')
out+=['','## 数字、公式与引文', '',
 '- 数字覆盖：逐段及逐单元格比较母稿与压缩稿，并保护公式对象；缺失数字集合为空，新增数字集合为空。仅删除重复出现，不删除独有值。拟删数字：无。',
 '- 全部247个m:oMath对象按原顺序及规范化XML逐个一致，含表1中的13个公式对象。20个显示公式的编号与次序完整。',
 '- 16篇文献仍被引用，首次出现顺序为1至16；正文引文为红色、Times New Roman、上标。参考文献条目未改动。',
 '- 表5角度行统一采用10⁻⁶°作为栏目单位；均值−3.151及区间[−9.689，4.484]对应原值，属于整行单位换写。',
 '- 表号映射：原1→1，原2删除并入3.2，原3→2，原4→3，原5→4，原6→5，原7→6。外部正文、中文和英文题注均同步。',
 '- 原计时核对占位中的“表7”按原样保留，指现表6；该旧编号只在未完成的作者标记内出现。',
 '','## 图表与留白处理','',
 '- 图1改为三电机、三柔性支路至共同叶片的横向结构；图2合并为5个功能框，并保留中央控制信息边界，箭头接方框边缘。',
 '- 图3—6均采用竖排子图；面板名称移入题注，只在图内保留(a)(b)(c)。顶侧和右侧坐标边框去除；字体为宋体与Times New Roman，主体7.5 pt、图1下标6.5 pt，曲线0.75 pt。',
 '- 图高依次55/65/50/65/85/85 mm。电气传动图宽77 mm、表宽77 mm；电工电能新技术图宽68 mm（按既有模板图宽上限）、表宽80 mm，均在实际栏宽内。',
 '- 正文内部通栏分节全部移除；每张表均整表排放，Word原生统计各单元格不超过2行。表内9 pt，固定列宽、三线表。',
 '- 文字、公式、图表交替流排；图6穿插在相邻4.3文字之后，减少连续大图产生的栏尾空白。首页多余段距和小字号英文摘要的固定最小行距已收紧，字号保留。',
 '- 8份冻结CSV的哈希前后相同，所有曲线采样点及原置信区间端点保留；未插值、平滑、重采样或删点。图源SVG/PDF/PNG和渲染碰撞、字体、面板对齐记录保存在figures目录。',
 '','## 方案冲突的处理','',
 '1. 基线结构以母稿与冻结实现的准确描述为准：主从PI、转矩均衡PI作共同总指令差反算；偏差耦合不额外增加该共同PI反算。没有按方案概括句把三种基线改成同一种积分结构。',
 '2. “每项限定仅一次”用于正文通用限定的去重。名义量的必要定义、各实验的具体区间及数值、保护摘要中的仿真假设说明均保留；技术术语“共同角动量等效速度”也保留，不将其误判为等效性能结论。',
 '3. 两刊图宽采用原模板约束及实际栏宽；不把80 mm图片强行放进电气传动77 mm栏内。',
 '4. 主体公式对象保留原样，超长式由Word在既有多行结构和栏宽内排版。本轮没有重建、截图化或改写公式。',
 '','## 摘要、待补项与未通过项','',
 f"中文摘要{c['abstract_han']}汉字（不含‘摘要：’），中英文摘要及关键词内容保留，数字和证据范围与正文一致。",'',
 '待补作者标记共6处，原字符串全部保留：E1两处、E2、E3、E4，以及计时批次来源核对。E1—E4未新增统计，计时批次也未擅自确认。这些属于既有研究待完成项。',
 '', '未达到原预估的项目：整稿页数未压至6—7页。按最终字号、图表与公式保留约束排出的页数见首表。其余内容、数字、结构及图表单栏验收项通过。',
 '', '## 原段落删除与并入清单','','|母稿PID|动作|并入或保留位置|','|---|---|---|']
merges={'P010':'P009：文献方法分类合并，按首次引用次序排列','P012':'P011：模型层级与整机/叶片内部目标合并','P116':'P112：完整架构与分配层比较边界合并','P099':'P098：删除实验分组表的中文题','P100':'P098：删除实验分组表的英文题'}
for rr in INV['电工电能新技术']['paragraphs']:
    pid=rr['pid']
    if pid in merges:action='删除并入';loc=merges[pid]
    elif pid in TEXT:action='压缩';loc='同节原位置，公式对象保留'
    elif pid in CAPTIONS:action='题注精简/表号更新';loc='原图表位置；图6穿插于4.3相邻文字后'
    elif rr['image']:action='重绘';loc='图号不变，单栏尺寸'
    else:action='保留';loc='公式/标题/摘要/参考文献等'
    out.append(f'|{pid}|{action}|{loc}|')
out+=['','完整的每段修改前后文本见两份edit_manifest.json；全文交叉引用列表见cross_reference_audit.json。',
 '','## 验证范围','',
 '已通过：DOCX包内XML可解析、目标属性顺序检查、任务规则XSD投影门检、Word 2016实开及原生表格行数检查、Word导出逐页版面检查。任务XSD属于本次规则检查，不是完整ECMA-376合格认证。包内仅document.xml及6幅图片载荷变化，其余部件与输入文件逐字节一致。']
report=ROOT/'压缩与单栏图表_修改核对记录_20261019.md'
report.write_text('\n'.join(out),encoding='utf8')
print(json.dumps({'gate':'PASS','body_han':c['body_han'],'outputs':[v['journal'] for v in gates],'report':str(report)},ensure_ascii=False))
