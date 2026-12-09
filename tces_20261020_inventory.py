from pathlib import Path
import json,hashlib,sys,zipfile,re
from lxml import etree
from docx import Document
sys.stdout.reconfigure(encoding='utf8')
TARGET=Path('D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版')
ROOT=TARGET/'按新模板编排与审阅_20261020'
ROOT.mkdir(exist_ok=True)
SOURCE=Path('D:/Three motors journal/paper/template_format_20261013/电工电能新技术模板/历次修订/精确文字复修与盲审_20261019/三电机共驱叶片变桨协调控制仿真研究_电工电能新技术_六项意见文字修订稿_20261020.docx')
TEMPLATE=Path('D:/Three motors journal/paper/电工技术学报/《电工技术学报》论文模板.docx')
RULE=Path('C:/Users/xuan1/Downloads/gpt (1).md')
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def xp(n,p):return etree.XPath(p,namespaces=NS)(n)
def sh(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stream(p):
    out='';mm=[]
    for c in p._p:
        if etree.QName(c).localname in ('oMath','oMathPara'):
            out+=f'⟪M{len(mm)}⟫';mm.append(''.join(xp(c,'.//m:t/text()')))
        elif etree.QName(c).localname!='pPr':out+=''.join(xp(c,'.//w:t/text()'))
    return out,mm
if __name__=='__main__':
 data={}
 for key,path in [('source',SOURCE),('template',TEMPLATE)]:
    d=Document(path);rows=[]
    for i,p in enumerate(d.paragraphs,1):
        s,m=stream(p)
        rows.append({'id':i,'style':p.style.style_id,'text':s,'math':m,'ppr':etree.tostring(p._p.pPr,encoding='unicode') if p._p.pPr is not None else ''})
    parts={}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if re.fullmatch('word/(header|footer|footnotes).*xml',name):parts[name]=z.read(name).decode('utf8')
    data[key]={'path':str(path),'sha256':sh(path),'paragraphs':rows,'tables':[[[c.text for c in row.cells] for row in t.rows] for t in d.tables],
               'sections':[{'cols':etree.tostring(s._sectPr,encoding='unicode')} for s in d.sections],
               'pictures':[{'width_cm':x.width.cm,'height_cm':x.height.cm} for x in d.inline_shapes],
               'OMML':len(xp(d._element,'.//m:oMath')),'parts':parts}
    (ROOT/f'{key}_编号文本.txt').write_text('\n'.join(f"P{x['id']:03} [{x['style']}] {x['text']}"+ ('\n  '+' | '.join(f'M{k}={v}' for k,v in enumerate(x['math'])) if x['math'] else '') for x in rows),encoding='utf8')
 (ROOT/'inventory.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({k:{'paragraphs':len(v['paragraphs']),'tables':len(v['tables']),'sections':len(v['sections']),'OMML':v['OMML'],'pictures':v['pictures']} for k,v in data.items()},ensure_ascii=False))
