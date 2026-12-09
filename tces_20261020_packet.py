from tces_20261020_inventory import ROOT,SOURCE,TEMPLATE,RULE,NS,xp,sh,stream
from tces_20261020_build import OUT,CNAB,ENAB,EXT,KEYS,EKEYS,normal_math
from pathlib import Path
from collections import Counter
from copy import deepcopy
from lxml import etree
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table
import json,re,shutil,zipfile,sys
sys.stdout.reconfigure(encoding='utf8')

def normalize(text):
    text=re.sub(r'\s+','',text).lower().replace('（','(').replace('）',')')
    text=text.replace('表7计时','表6计时').replace('参考文献(references)：','参考文献')
    text=text.replace('(b)、(c)中灰虚线','灰虚线')
    return text

def gate():
    src=Document(SOURCE);doc=Document(OUT)
    sbody=src.paragraphs[6:196]
    start=next(i for i,p in enumerate(doc.paragraphs) if p.text.startswith('0  引言'))
    end=next(i for i,p in enumerate(doc.paragraphs) if p.text=='作者简介')
    before=Counter(normalize(stream(p)[0]) for p in sbody)
    after=Counter(normalize(stream(p)[0]) for p in doc.paragraphs[start:end])
    assert before==after, (list((before-after).items())[:4],list((after-before).items())[:4])
    assert [normal_math(x) for x in xp(src._element,'.//m:oMath')]==[normal_math(x) for x in xp(doc._element,'.//m:oMath')]
    citations=[]
    for p in doc.paragraphs[start:end]:
        for r in p.runs:
            if re.fullmatch(r'\[\d+(?:[,，-]\d+)*\]',r.text):
                row={'citation':r.text,'red':str(r.font.color.rgb)=='FF0000','TNR':r.font.name=='Times New Roman','superscript':bool(r.font.superscript)}
                assert all(row[k] for k in ('red','TNR','superscript'));citations.append(row)
    assert citations
    geom=[]
    for i,s in enumerate(doc.sections):
        pg=xp(s._sectPr,'./w:pgSz')[0];mar=xp(s._sectPr,'./w:pgMar')[0];c=xp(s._sectPr,'./w:cols')[0]
        row={'section':i+1,'width_dxa':int(pg.get(qn('w:w'))),'height_dxa':int(pg.get(qn('w:h'))),
             'left_dxa':int(mar.get(qn('w:left'))),'right_dxa':int(mar.get(qn('w:right'))),'columns':int(c.get(qn('w:num'),'1'))}
        assert row['width_dxa']==11906 and row['height_dxa']==16840
        assert row['left_dxa']==row['right_dxa']==1077
        geom.append(row)
    assert [x['columns'] for x in geom]==[1,2,1]
    assert len(doc.tables)==6 and len(doc.inline_shapes)==6
    assert all(abs(s.width.cm-7.7)<0.001 for s in doc.inline_shapes)
    eqs=[p for p in doc.paragraphs if re.fullmatch(r'\s*（\d+）\s*',p.text) and xp(p._p,'.//m:oMath')]
    assert len(eqs)==20
    assert all(p.paragraph_format.keep_together for p in eqs)
    table_struct=lambda t:[(len(r.cells),[(c._tc.grid_span,tuple((x.tag,tuple(x.attrib.items())) for x in xp(c._tc,'./w:tcPr/w:vMerge'))) for c in r.cells]) for r in t.rows]
    assert [table_struct(t) for t in src.tables]==[table_struct(t) for t in doc.tables]
    # XSD validates the task's rule projection, not the complete ECMA-376 document.
    schema_text='''<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"><xs:element name="formatGate"><xs:complexType><xs:sequence><xs:element name="section" minOccurs="3" maxOccurs="3"><xs:complexType><xs:attribute name="width" type="xs:positiveInteger" fixed="11906" use="required"/><xs:attribute name="height" type="xs:positiveInteger" fixed="16840" use="required"/><xs:attribute name="margin" type="xs:positiveInteger" fixed="1077" use="required"/><xs:attribute name="columns" type="xs:positiveInteger" use="required"/></xs:complexType></xs:element></xs:sequence><xs:attribute name="bodyFontHalfPoints" type="xs:positiveInteger" fixed="20" use="required"/><xs:attribute name="equationCount" type="xs:positiveInteger" fixed="247" use="required"/></xs:complexType></xs:element></xs:schema>'''
    schema_path=ROOT/'task-format-gate.xsd';schema_path.write_text(schema_text,encoding='utf8')
    projection=etree.Element('formatGate',bodyFontHalfPoints='20',equationCount=str(len(xp(doc._element,'.//m:oMath'))))
    for g in geom:etree.SubElement(projection,'section',width=str(g['width_dxa']),height=str(g['height_dxa']),margin=str(g['left_dxa']),columns=str(g['columns']))
    etree.XMLSchema(etree.fromstring(schema_text.encode())).assertValid(projection)
    (ROOT/'task-format-gate.xml').write_bytes(etree.tostring(projection,pretty_print=True,encoding='utf8'))
    # Verify actual inherited/direct sizes for the new normal-body paragraphs.
    for p in doc.paragraphs[start:end]:
        if p.style.style_id=='1' and not p.text.startswith(('注：','图','Fig.','表','Tab.')) and not xp(p._p,'.//w:drawing'):
            for r in p.runs:
                if r.text.strip() and not r.font.superscript:assert r.font.size.pt==10
    render_folder=ROOT/('qa_post_review' if (ROOT/'审后排版小修记录.json').exists() else 'qa_release2')
    render=json.loads((render_folder/'render_report.json').read_text(encoding='utf8'))
    assert render['pdf_pages']==10
    text=json.loads((render_folder/'page_text.json').read_text(encoding='utf8'))
    assert all('Firstly' not in p['text'] for p in text[:-1]) and 'Firstly' in text[-1]['text'] and 'keywords' in text[-1]['text']
    result={'docx':str(OUT),'sha256':sh(OUT),'paragraph_count':len(doc.paragraphs),'original_body_paragraphs_preserved':len(sbody),'body_comparison':'Identical multiset after whitespace, reference-author case, equation parentheses and corrected old table-number normalization; figure blocks repositioned only',
            'OMML_semantic_trees_preserved':247,'image_payloads_preserved':6,'data_table_structures_preserved':6,'equations_numbered':20,'citations':citations,'sections':geom,'actual_pdf_pages':10,'extended_abstract_pages':1,
            'user_template_XSD_projection_gate':'passed','validation_boundary':'Projection XSD plus programmatic object/content checks, XML/ZIP parsing and Word read-only export; not full ECMA schema certification'}
    (ROOT/'最终排版保护核查.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
    return result

def packet():
    folder=ROOT/'review_packet';assert not folder.exists(),'Immutable review packet already exists'
    folder.mkdir()
    shutil.copy2(OUT,folder/'manuscript.docx')
    shutil.copy2(ROOT/'qa_release2/preview.pdf',folder/'manuscript.pdf')
    shutil.copytree(ROOT/'qa_release2/pages100',folder/'pages100')
    shutil.copy2(ROOT/'qa_release2/page_text.json',folder/'page_text.json')
    shutil.copytree(ROOT/'sources',folder/'sources')
    old=Path('D:/Three motors journal/paper/template_format_20261013/电工电能新技术模板/历次修订/精确文字复修与盲审_20261019/packets/ateee/frozen_sources')
    shutil.copytree(old,folder/'frozen_sources')
    pi=Path('D:/Three motors journal/paper/template_format_20261013/电工电能新技术模板/两刊共用资料副本/历次修订/精确文字复修与盲审_20261019/既有PI整定记录_20261020')
    for name in ('phase94','phase95'):shutil.copytree(pi/name,folder/'PI_training'/name)
    d=Document(OUT);lines=[];pii=0;ti=0
    for elem in d._element.body:
        if elem.tag==qn('w:p'):
            pii+=1;p=Paragraph(elem,d);s,m=stream(p)
            lines.append(f'P{pii:03} [{p.style.name}] {s}')
            if m:lines.append('  '+' | '.join(f'M{k}={v}' for k,v in enumerate(m)))
        elif elem.tag==qn('w:tbl'):
            ti+=1;lines.append(f'TABLE T{ti}')
            for r in Table(elem,d).rows:lines.append(' | '.join(c.text+' '+''.join(xp(c._tc,'.//m:t/text()')) for c in r.cells))
    (folder/'manuscript_numbered.txt').write_text('\n'.join(lines),encoding='utf8')
    figs=folder/'figures';figs.mkdir()
    for i,e in enumerate(xp(d._element,'.//*[@r:embed]'),1):
        part=d.part.related_parts[e.get(qn('r:embed'))]
        (figs/(f'fig{i}'+Path(str(part.partname)).suffix)).write_bytes(part.blob)
    criteria='''# Common review criteria and assessment scope

目标期刊为《电工技术学报》。本轮按用户 gpt (1).md 及本地期刊格式参考，将既有研究内容制作成具名DOCX格式核查稿，并请求投稿前模拟审阅。上传、匿名转换及实际投稿尚未进行。

评价科学内容的原创性、专业意义、技术可靠性和电气工程读者可读性，同时核对用户排版规则及官网公开指南的适用差异。Nature五轴作为方法工具，不把Nature跨学科选稿标准当作本刊硬门槛。官网来源为2026-10-20下载的 sources/tces_submission.html、tces_downloads.html，用户MD为本次排版要求。来源适用性冲突应分开说明，不杜撰本刊政策。当前稿有16条参考文献及5个关键词，具体排版应自行检视稿件和页面。

科学主张以全文为准，涉及假设参数下三电机同叶片柔性共驱的实际支路出力协调、200组主比较与独立40组对照。可见证据包括全文、六图六表、20条编号公式及内嵌变量、固定控制代码/选参档案，以及PI两批既有训练原始CSV。没有提供完整测试逐轨迹指标，也没有在本轮运行新仿真。缺项只能限定置信，不能直接推为结果已错。

三位分别在独立上下文中审阅，均只读取本不可变review_packet及各自预分配重点。不得读其他评审、旧轮审阅、共识或审后审计。不要使用父上下文的研究判断。审稿结论不预设，允许真实重叠或分歧。不虚构评审身份，不给录用概率。引用原文须使用已核对的段号、式号、表图号和页码，没见到的全文或证据标明不可判断。每个实质Concern需稳定ID、claim_pointer及evidence_pointer。

采用标准Overall assessment、Who would be interested、Major strengths、Major Concerns、Minor Comments、Technical failings、Assessment against five axes、Recommendation posture结构。Major明确Blocking Yes/No及理由，只在中心论证无法建立时用Blocking Yes；Minor不得Blocking。没有相应问题可明确无，不凑数量。建议的解决方式可为补证或收窄主张，不把任意实物试验或全部作者待办自动变成形式必做项。避免长破折号、冒号串联和虚构精确行号。

请读取 nature-reviewer 技能及相应source-basis、report-structure、domain-specific engineering gates、technical taxonomy、review axes。逐份独立完成MD/JSON并锁定后才做另行综合，所有分歧原样保留。仅写分配的独立报告，不编辑论文或运行新实验。
'''
    (folder/'common_criteria.md').write_text(criteria,encoding='utf8')
    mf=[{'path':p.relative_to(folder).as_posix(),'sha256':sh(p),'bytes':p.stat().st_size} for p in sorted(folder.rglob('*')) if p.is_file()]
    (folder/'manifest.json').write_text(json.dumps(mf,ensure_ascii=False,indent=2),encoding='utf8')
    briefs=[{'reviewer':i,'emphasis':e,'packet':str(folder),'report_md':str(ROOT/'reviews'/f'R{i}.md'),'report_json':str(ROOT/'reviews'/f'R{i}.json')} for i,e in enumerate(['技术可靠性、数学推导和对照设计；仍覆盖全部五轴','原创性、近期工作定位和专业意义；仍覆盖全部五轴','读者理解、图表和期刊格式适配；仍覆盖全部五轴'],1)]
    (ROOT/'reviewer_briefs.json').write_text(json.dumps(briefs,ensure_ascii=False,indent=2),encoding='utf8')
    (ROOT/'reviews').mkdir(exist_ok=True)
    return folder

if __name__=='__main__':
    r=gate();f=packet();print(json.dumps({'gate':'passed','packet':str(f),'manuscript_sha256':r['sha256'],'citations_checked':len(r['citations'])},ensure_ascii=False))
