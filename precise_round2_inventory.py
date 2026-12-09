from pathlib import Path
import json,hashlib,re
from docx import Document
from docx.oxml.ns import qn
from lxml import etree
BASE=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015')
SOURCE=BASE/'五千字压缩与单栏图表_20261019'
ROOT=BASE/'精确文字复修与盲审_20261019'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
def xp(node,p):return etree.XPath(p,namespaces=NS)(node)
def stream(p):
    ss='';math=[]
    for ch in p._p:
        if ch.tag in (qn('m:oMath'),qn('m:oMathPara')):
            ss+=f'⟪M{len(math)}⟫';math.append(''.join(xp(ch,'.//m:t/text()')))
        elif ch.tag!=qn('w:pPr'):ss+=''.join(xp(ch,'.//w:t/text()'))
    return ss,math
if __name__=='__main__':
    ROOT.mkdir(exist_ok=True);data={}
    for j,code in [('电工电能新技术','ateee'),('电气传动','drive')]:
        p=next(SOURCE.glob('*_'+j+'_五千字*.docx'));d=Document(p);rows=[]
        for i,pp in enumerate(d.paragraphs):
            s,m=stream(pp)
            rows.append({'index':i,'stream':s,'math':m,'ppr':etree.tostring(pp._p.pPr,encoding='unicode') if pp._p.pPr is not None else '', 'tags':[etree.QName(ch).localname for ch in pp._p]})
        data[code]={'journal':j,'source':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'paragraphs':rows,'OMML':len(xp(d._element,'.//m:oMath'))}
        lines=[]
        for row in rows:
            lines.append(f"P{row['index']+1:03} {row['stream']}")
            if row['math']:lines.append('  '+' | '.join(f'M{k}={s}' for k,s in enumerate(row['math'])))
        (ROOT/f'{code}_source_streams.txt').write_text('\n'.join(lines),encoding='utf8')
    (ROOT/'input_inventory.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:{'source':v['source'],'sha':v['sha256'],'OMML':v['OMML']} for k,v in data.items()},ensure_ascii=False))
