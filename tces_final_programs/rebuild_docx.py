"""Minimal, relocatable Figure 1 and five-paragraph manuscript update."""
from __future__ import annotations
import argparse
from copy import deepcopy
import hashlib
import json
import re
from pathlib import Path
from zipfile import ZipFile
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from lxml import etree

SOURCE_SHA = '066826d928761e92365ed50df94e7c7ce92f7d25c75106129d15de57f78f3909'
NAME = '三电机共驱叶片变桨协调控制仿真研究_电工技术学报_终稿_20261021.docx'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(element):
    return etree.tostring(element, method='c14n')


def text(paragraph):
    return ''.join(paragraph._p.xpath('.//w:t/text()'))


def replace(paragraph, old, new):
    nodes = paragraph._p.xpath('.//w:t')
    value = ''.join(n.text or '' for n in nodes)
    assert value.count(old) == 1, (old, value)
    start = value.index(old)
    end = start+len(old)
    offset = 0
    first = True
    for node in nodes:
        t = node.text or ''
        left, right = offset, offset+len(t)
        if right > start and left < end:
            a, b = max(0, start-left), min(len(t), end-left)
            node.text = t[:a] + (new if first else '') + t[b:]
            first = False
            node.set(qn('xml:space'), 'preserve')
        offset = right


def w_run(value, size=15, italic=False, sub=False):
    r = OxmlElement('w:r')
    pr = OxmlElement('w:rPr')
    fonts = OxmlElement('w:rFonts')
    for key, font in [('ascii','Times New Roman'), ('hAnsi','Times New Roman'), ('eastAsia','宋体'), ('cs','Times New Roman')]:
        fonts.set(qn('w:'+key), font)
    pr.append(fonts)
    if italic:
        pr.append(OxmlElement('w:i'))
    sz = OxmlElement('w:sz')
    sz.set(qn('w:val'),str(size))
    pr.append(sz)
    if sub:
        alignment = OxmlElement('w:vertAlign')
        alignment.set(qn('w:val'),'subscript')
        pr.append(alignment)
    r.append(pr)
    t = OxmlElement('w:t')
    t.text = value
    t.set(qn('xml:space'),'preserve')
    r.append(t)
    return r


def symbol(paragraph, base, sub=None):
    paragraph._p.append(w_run(base, italic=True))
    if sub:
        # Word scales a subscript run to roughly two thirds of its point size.
        # Nine nominal points therefore give approximately six printed points.
        paragraph._p.append(w_run(sub, size=18, italic=sub in ('i','β'), sub=True))


def build(source, figure, output):
    assert sha(source) == SOURCE_SHA, 'The input is not the verified pre-Figure-1 manuscript.'
    before = Document(source)
    doc = Document(source)
    changes = []
    def change(index, old, new):
        p = doc.paragraphs[index-1]
        replace(p, old, new)
        changes.append({'paragraph_1based': index, 'from': old, 'to': new})
    change(10, 'drive a common blade', 'drive a single blade')
    change(13, '尽管共同叶片约束了终端整体桨距运动', '尽管同一叶片约束了终端整体桨距运动')
    change(25, 'Fig.1  Three-motor common-blade drive with elastic branches',
           'Fig.1  Three-motor drive of one blade through elastic branches')
    p = doc.paragraphs[25]
    assert text(p) == '注：三支路共享叶片运动，弹性变形及传递转矩可不同；N、k、c、τ分别为减速比、刚度、阻尼及支路转矩。'
    for child in list(p._p):
        if child.tag != qn('w:pPr'):
            p._p.remove(child)
    p._p.append(w_run('注：三支路共享叶片运动，弹性变形及传递转矩可不同；'))
    for i, base in enumerate(('N','k','c','τ')):
        if i:
            p._p.append(w_run('、'))
        symbol(p, base, 'i')
    p._p.append(w_run('分别为减速比、刚度、阻尼及支路传给叶片的转矩，'))
    symbol(p,'J','β')
    p._p.append(w_run('、'))
    symbol(p,'b','β')
    p._p.append(w_run('为叶片惯量与摩擦系数；'))
    symbol(p,'M','load')
    p._p.append(w_run('为阻碍叶片正向变桨的外负载转矩，与式(2)一致。'))
    changes.append({'paragraph_1based':26,'change':'Expanded caption with italic variables and formatted subscripts.'})
    # Insert clarification beside the existing OMML v without modifying that object.
    p = doc.paragraphs[47]
    assert text(p).startswith('上层ADRC采用共同角动量等效速度（rad/s）')
    opens = [n for n in p._p.xpath('./w:r') if ''.join(n.xpath('./w:t/text()')) == '（']
    assert len(opens) == 2
    anchor = opens[0]
    # Keep its original opening bracket and its original run properties.
    for value, italic in [('拉丁字母，区别于',False), ('ν',True), ('，',False)]:
        new = w_run(value, size=20, italic=italic)
        anchor.addnext(new)
        anchor = new
    changes.append({'paragraph_1based':48,'change':'Distinguished Latin v from Greek nu; both original OMML objects untouched.'})
    part = doc.part.related_parts[doc.inline_shapes[0]._inline.graphic.graphicData.pic.blipFill.blip.embed]
    image_name = str(part.partname).lstrip('/')
    # Compress Figure 1's internal spacing at unchanged 8/6 pt type sizes.
    # Its 77 mm width, all other images, columns and paragraph styles stay fixed.
    doc.inline_shapes[0].height = 147*12700
    first_image_p = doc.inline_shapes[0]._inline.xpath('ancestor::w:p')[0]
    image_paragraph = next(i for i,p in enumerate(doc.paragraphs,1) if p._p is first_image_p)
    output.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(source) as src, ZipFile(output,'w') as dst:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == 'word/document.xml':
                data = etree.tostring(doc._element, encoding='UTF-8', xml_declaration=True, standalone=True)
            elif info.filename == image_name:
                data = figure.read_bytes()
            dst.writestr(info,data)
    after = Document(output)
    checks = {}
    checks['original_248_OMML_XML_identical'] = ([canonical(x) for x in before._element.xpath('.//m:oMath')]
                                               == [canonical(x) for x in after._element.xpath('.//m:oMath')]
                                               and len(after._element.xpath('.//m:oMath')) == 248)
    checks['all_table_XML_identical'] = [canonical(t._tbl) for t in before.tables] == [canonical(t._tbl) for t in after.tables]
    checks['all_sections_identical'] = [canonical(x._sectPr) for x in before.sections] == [canonical(x._sectPr) for x in after.sections]
    checks['other_five_image_sizes_and_drawing_XML_identical'] = [canonical(x) for x in before._element.xpath('.//w:drawing')][1:] == [canonical(x) for x in after._element.xpath('.//w:drawing')][1:]
    checks['figure1_width_preserved_height_within_spec'] = before.inline_shapes[0].width == after.inline_shapes[0].width and after.inline_shapes[0].height == 147*12700
    checks['all_paragraph_properties_identical'] = [None if p._p.pPr is None else canonical(p._p.pPr) for p in before.paragraphs] == [None if p._p.pPr is None else canonical(p._p.pPr) for p in after.paragraphs]
    # Citation XML is an intentionally strict preservation test.
    def citations(doc):
        return [canonical(r) for r in doc._element.xpath('.//w:r')
                if re.fullmatch(r'\[\d+(?:[,，\-–]\d+)*\]', ''.join(r.xpath('./w:t/text()')))]
    checks['all_citation_text_and_existing_color_XML_identical'] = citations(before) == citations(after) and len(citations(after)) > 0
    allowed = {10,13,25,26,48,image_paragraph}
    actual = [i for i,(a,b) in enumerate(zip(before.paragraphs,after.paragraphs),1) if canonical(a._p)!=canonical(b._p)]
    checks['only_five_text_paragraphs_and_figure1_drawing_changed'] = set(actual) == allowed
    with ZipFile(source) as src, ZipFile(output) as dst:
        changed_parts = [name for name in src.namelist() if src.read(name)!=dst.read(name)]
    checks['only_document_and_figure1_parts_changed'] = set(changed_parts) == {'word/document.xml', image_name}
    checks['source_unchanged'] = sha(source)==SOURCE_SHA
    report = {'status':'PASS' if all(checks.values()) else 'FAIL','checks':checks,'changes':changes,
              'original_math_objects':248,'output_math_objects':len(after._element.xpath('.//m:oMath')),
              'changed_package_parts':changed_parts,'changed_paragraphs_1based':actual,
              'source_sha256':SOURCE_SHA,'output_sha256':sha(output),'figure_sha256':sha(figure)}
    (output.parent/'正文与公式保护核验.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    assert all(checks.values()),checks
    print(json.dumps({'status':report['status'],'output':str(output),'math_objects':report['output_math_objects']},ensure_ascii=False))
    return report


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    here = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser()
    ap.add_argument('--source',type=Path,default=here/'inputs/修改前文稿.docx')
    ap.add_argument('--figure',type=Path,required=True)
    ap.add_argument('--out',type=Path,default=here/'output'/NAME)
    args = ap.parse_args()
    build(args.source,args.figure,args.out)
