from pathlib import Path
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
import json, re, hashlib

BASE=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015')
ROOT=BASE/'五千字压缩与单栏图表_20261019'
SRC=BASE/'分阶段方案修订_20261019'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
def extract(p):
    out='';maths=[]
    for ch in p._p:
        if ch.tag in (qn('m:oMath'),qn('m:oMathPara')):
            out+=f'⟪M{len(maths)}⟫'; maths.append(''.join(etree.XPath('.//m:t/text()',namespaces=NS)(ch)))
        elif ch.tag!=qn('w:pPr'):
            out+=''.join(etree.XPath('.//w:t/text()',namespaces=NS)(ch))
    return out,maths
all_inv={}
for j in ('电工电能新技术','电气传动'):
    file=SRC/f'三电机共驱叶片变桨协调控制仿真研究_{j}_分阶段修订稿_20261019.docx'
    doc=Document(file);items=[]
    for idx,p in enumerate(doc.paragraphs):
        st,ma=extract(p)
        if st.strip() or p._p.xpath('.//w:drawing'):
            items.append({'pid':f'P{len(items)+1:03}','index':idx,'stream':st,'maths':ma,'image':bool(p._p.xpath('.//w:drawing')),'style':p.style.name})
    tables=[]
    for idx,t in enumerate(doc.tables):
        rows=[]
        for row in t.rows:
            rows.append([[extract(p) for p in c.paragraphs] for c in row.cells])
        tables.append(rows)
    all_inv[j]={'file':str(file),'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'paragraphs':items,'tables':tables}
ROOT.mkdir(exist_ok=True)
(ROOT/'source_inventory.json').write_text(json.dumps(all_inv,ensure_ascii=False,indent=2),encoding='utf-8')
lines=[]
for r in all_inv['电工电能新技术']['paragraphs']:
    lines.append(f"{r['pid']} i{r['index']:03} {r['stream']}")
    if r['maths']: lines.append('  '+ ' | '.join(f'M{i}={v}' for i,v in enumerate(r['maths'])))
(ROOT/'mother_streams.txt').write_text('\n'.join(lines),encoding='utf-8')
print(json.dumps({j:{'hash':v['sha256'],'paragraphs':len(v['paragraphs']),'tables':len(v['tables'])} for j,v in all_inv.items()},ensure_ascii=False))
