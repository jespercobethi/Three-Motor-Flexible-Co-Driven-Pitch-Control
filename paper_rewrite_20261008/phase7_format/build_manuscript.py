from pathlib import Path
import re, json, shutil, hashlib, argparse
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
from omml_math import omath

ROOT=Path(__file__).resolve().parent.parent
OUTPUT=ROOT/'deliverables'
STEM='三电机共同叶片变桨协调控制论文_20261009'
AUTH=Path('D:/Three motors journal/results/s7_reproduce_20261008_122133_202/paper')
NOM=Path('D:/Three motors journal/paper/figures')

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def font(run,size=None,bold=None):
    run.font.name='Times New Roman'
    if size is not None: run.font.size=Pt(size)
    if bold is not None: run.font.bold=bold
    run.font.color.rgb=RGBColor(0,0,0)
    rf=run._element.get_or_add_rPr().get_or_add_rFonts()
    for key,val in [('ascii','Times New Roman'),('hAnsi','Times New Roman'),('eastAsia','宋体'),('cs','Times New Roman')]: rf.set(qn('w:'+key),val)
    return run

def text_run(p,text,size=None):
    parts=re.split(r'(\*\*.*?\*\*|`[^`]+`)',text)
    for part in parts:
        if not part: continue
        bold=part.startswith('**'); part=part[2:-2] if bold else part
        code=part.startswith('`'); part=part[1:-1] if code else part
        r=font(p.add_run(part),size,bold)
        if code:
            r.font.name='Consolas'; r._element.rPr.rFonts.set(qn('w:ascii'),'Consolas');r._element.rPr.rFonts.set(qn('w:hAnsi'),'Consolas')
            r.font.size=Pt(size or 9)
    return p

def configure(doc):
    sec=doc.sections[0]
    sec.page_width=Cm(21);sec.page_height=Cm(29.7)
    sec.top_margin=sec.bottom_margin=Cm(2.1)
    sec.left_margin=sec.right_margin=Cm(2.2)
    sec.header_distance=sec.footer_distance=Cm(.8)
    settings=doc.settings.element
    math=OxmlElement('m:mathPr');mf=OxmlElement('m:mathFont');mf.set(qn('m:val'),'Cambria Math');math.append(mf);settings.append(math)
    for name,size in [('Normal',11),('Title',18),('Subtitle',11),('Heading 1',14),('Heading 2',12),('Heading 3',11),('Caption',10)]:
        st=doc.styles[name];st.font.name='Times New Roman';st.font.size=Pt(size);st.font.color.rgb=RGBColor(0,0,0)
        rpr=st.element.get_or_add_rPr();rf=rpr.get_or_add_rFonts();rf.set(qn('w:eastAsia'),'宋体');rf.set(qn('w:ascii'),'Times New Roman');rf.set(qn('w:hAnsi'),'Times New Roman')
        pf=st.paragraph_format;pf.line_spacing=1.25;pf.space_before=Pt(0);pf.space_after=Pt(4)
        pf.widow_control=True
        if name=='Normal': pf.first_line_indent=Pt(22)
        else: pf.first_line_indent=Pt(0)
        if name.startswith('Heading'):
            st.font.bold=True;pf.keep_with_next=True;pf.space_before=Pt(10);pf.space_after=Pt(6)
        if name=='Title': st.font.bold=True;pf.space_after=Pt(8);pf.alignment=WD_ALIGN_PARAGRAPH.CENTER
        if name=='Subtitle': st.font.bold=True;st.font.italic=False;pf.alignment=WD_ALIGN_PARAGRAPH.CENTER;pf.space_after=Pt(10)
        if name=='Caption':pf.space_before=Pt(4);pf.space_after=Pt(6)
    for border in list(doc.styles.element.iter(qn('w:pBdr'))):border.getparent().remove(border)
    foot=sec.footer.paragraphs[0];foot.alignment=WD_ALIGN_PARAGRAPH.CENTER;foot.paragraph_format.first_line_indent=Pt(0)
    r=font(foot.add_run(),9)
    f=OxmlElement('w:fldSimple');f.set(qn('w:instr'),'PAGE');rr=OxmlElement('w:r');tt=OxmlElement('w:t');tt.text='1';rr.append(tt);f.append(rr);foot._p.append(f)
    doc.core_properties.title='报告能力约束下三电机共同叶片变桨协调控制仿真研究'
    doc.core_properties.author='';doc.core_properties.last_modified_by=''
    doc.core_properties.subject='假设模型与冻结配对证据下的支路出力协调'
    doc.core_properties.comments=''

def no_borders(t):
    pr=t._tbl.tblPr;b=OxmlElement('w:tblBorders')
    for edge in ('top','left','bottom','right','insideH','insideV'):
        e=OxmlElement('w:'+edge);e.set(qn('w:val'),'nil');b.append(e)
    pr.append(b)

def equation(doc,latex,index):
    t=doc.add_table(rows=1,cols=2);t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER
    t.columns[0].width=Cm(15.5);t.columns[1].width=Cm(1.1);no_borders(t)
    for c,w in zip(t.rows[0].cells,[15.5,1.1]):
        c.width=Cm(w);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p=c.paragraphs[0];p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.space_before=Pt(2);p.paragraph_format.space_after=Pt(3);p.paragraph_format.line_spacing=1.0
    p=t.cell(0,0).paragraphs[0];p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    math=omath(latex)
    for rp in math.iter(qn('w:rPr')):
        sz=OxmlElement('w:sz');sz.set(qn('w:val'),'20' if index in (6,14) else '21');rp.append(sz)
    p._p.append(math)
    label=t.cell(0,1).paragraphs[0];label.alignment=WD_ALIGN_PARAGRAPH.RIGHT;text_run(label,'('+str(index)+')',10)
    rowpr=t.rows[0]._tr.get_or_add_trPr();rowpr.append(OxmlElement('w:cantSplit'))
    return t

def data_table(doc,lines,index):
    rows=[[c.strip() for c in line.strip().strip('|').split('|')] for line in lines]
    rows=[row for row in rows if not all(re.fullmatch(r':?-+:?',c) for c in row)]
    n=len(rows[0]);t=doc.add_table(rows=1,cols=n);t.autofit=False;t.alignment=WD_TABLE_ALIGNMENT.CENTER
    widths={1:[3.2,6.0,3.8,3.6],2:[3.7,2.5,4.6,3.7,2.1],3:[5.5,3.2,3.8,2.0,2.1],4:[5.5,3.2,3.8,2.0,2.1],5:[4.0,2.4,2.7,5.9,1.6],6:[4.3,2.6,3.0,3.3,3.4]}.get(index,[3.0,7.2,6.4])
    if len(widths)!=n: widths=[16.6/n]*n
    for col,w in zip(t.columns,widths): col.width=Cm(w)
    for ri,row in enumerate(rows):
        cells=t.rows[0].cells if ri==0 else t.add_row().cells
        for ci,(cell,txt) in enumerate(zip(cells,row)):
            cell.width=Cm(widths[ci]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p=cell.paragraphs[0];p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.line_spacing=1.1;p.paragraph_format.space_after=Pt(3);p.paragraph_format.space_before=Pt(3)
            p.paragraph_format.keep_with_next=ri<len(rows)-1
            if ci>0 and index not in (1,7):p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            text_run(p,txt,8.5 if index in (5,7) else 9)
            if ri==0:
                for r in p.runs:r.bold=True
            # Compact white cells and explicit three-line table borders.
            borders=OxmlElement('w:tcBorders')
            for edge in ('top','bottom'):
                visible=(ri==0) if edge=='top' else ri in (0,len(rows)-1)
                b=OxmlElement('w:'+edge);b.set(qn('w:val'),'single' if visible else 'nil');b.set(qn('w:sz'),'8' if visible else '0');b.set(qn('w:color'),'333333');borders.append(b)
            cell._tc.get_or_add_tcPr().append(borders)
        pr=t.rows[ri]._tr.get_or_add_trPr();pr.append(OxmlElement('w:cantSplit'))
        if ri==0:pr.append(OxmlElement('w:tblHeader'))
    p=doc.add_paragraph();p.paragraph_format.space_after=Pt(2);p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.line_spacing=.2
    return t

def assets():
    OUTPUT.mkdir(exist_ok=True);(OUTPUT/'figures').mkdir(exist_ok=True)
    manifest=[]
    files=[(NOM/'fig_structure_three_branch.png','fig_structure_three_branch.png'),(NOM/'fig_information_flow.png','fig_information_flow.png'),(AUTH/'primary_zoom.png','primary_zoom.png'),(AUTH/'representative_trajectories.png','representative_trajectories.png'),(AUTH/'phase96_n40/methods_compare.png','phase96_methods.png')]
    for src,name in files:
        target=OUTPUT/'figures'/name
        if not target.exists():shutil.copy2(src,target)
        manifest.append({'source':str(src),'source_sha256':digest(src),'delivered':str(target),'delivered_sha256':digest(target),'bytes':target.stat().st_size})
    (ROOT/'phase7_format/figure_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')

def assemble():
    body=(ROOT/'phase4_draft/draft.md').read_text(encoding='utf-8')
    abstract=(ROOT/'phase5_abstract/abstract.md').read_text(encoding='utf-8')
    appendix=(ROOT/'phase7_format/appendices.md').read_text(encoding='utf-8')
    title,rest=body.split('\n',1)
    en_title='Simulation Study of Three-Motor Common-Blade Pitch Coordination under Reported Drive-Capacity Constraints'
    combined=title+'\n\n'+en_title+'\n\n'+abstract.strip()+'\n\n'+rest.strip()+'\n\n'+appendix.strip()+'\n'
    combined=combined.replace('ω꜀','ωc')
    path=OUTPUT/(STEM+'.md');path.write_text(combined,encoding='utf-8')
    return path,combined

def build(probe=False):
    assets();path,text=assemble();doc=Document();configure(doc)
    if probe:
        doc.add_heading('公式与中文排版渲染试件',0)
        equations={int(re.search(r'\\tag\{(\d+)\}',block).group(1)):block for block in re.findall(r'\\\[(.*?)\\\]',text,re.S)}
        for n in (1,6,10,14,20):
            latex=equations[n]
            doc.add_paragraph('式'+str(n)+'用于核查分式、上下标、矩阵与对齐结构。')
            equation(doc,latex,n)
        out=ROOT/'phase7_format/render_probe.docx';doc.save(out);print(json.dumps({'probe':str(out)},ensure_ascii=False));return
    lines=text.splitlines();i=0;counts={'equations':0,'figures':0,'data_tables':0};abstract=False;references=False;body_started=False;backmatter=False
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line=='\\[':
            chunk=[];i+=1
            while i<len(lines) and lines[i].strip()!='\\]':chunk.append(lines[i]);i+=1
            latex='\n'.join(chunk);n=int(re.search(r'\\tag\{(\d+)\}',latex).group(1));equation(doc,latex,n);counts['equations']+=1;i+=1;continue
        if line.startswith('|'):
            chunk=[]
            while i<len(lines) and lines[i].strip().startswith('|'):chunk.append(lines[i]);i+=1
            counts['data_tables']+=1;data_table(doc,chunk,counts['data_tables']);continue
        if line.startswith('!['):
            m=re.fullmatch(r'!\[([^]]*)\]\(([^)]+)\)',line)
            pic=path.parent/m.group(2);w,h=Image.open(pic).size
            width=min(16.6,15.5*w/h)
            p=doc.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(0)
            r=p.add_run();shape=r.add_picture(str(pic),width=Cm(width));shape._inline.docPr.set('descr',m.group(1));counts['figures']+=1;i+=1;continue
        if line.startswith('# '):
            p=doc.add_paragraph(line[2:],style='Title');p.paragraph_format.keep_with_next=True;i+=1;continue
        if line.startswith('## '):
            heading=line[3:]
            if heading=='1 引言' and not body_started:doc.add_page_break();body_started=True
            abstract=heading in ('摘要','Abstract');references=heading=='参考文献'
            if references:backmatter=True
            p=doc.add_paragraph(heading,style='Heading 1');i+=1;continue
        if line.startswith('### '):
            doc.add_paragraph(line[4:],style='Heading 2');i+=1;continue
        if i==2 and line.startswith('Simulation Study'):
            doc.add_paragraph(line,style='Subtitle');i+=1;continue
        if re.match(r'^(图|表)\d+\s',line):
            p=doc.add_paragraph(style='Caption');text_run(p,line,10);p.paragraph_format.first_line_indent=Pt(0)
            if line.startswith('表'):p.paragraph_format.keep_with_next=True
            else:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        else:
            p=doc.add_paragraph();text_run(p,line,9.5 if references else (10.5 if abstract or backmatter else 11))
            if abstract:p.paragraph_format.line_spacing=1.15
            if backmatter:p.paragraph_format.line_spacing=1.15
            if line.startswith(('Keywords:','关键词：')):p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.space_after=Pt(8)
            if references:p.paragraph_format.first_line_indent=Cm(-.7);p.paragraph_format.left_indent=Cm(.7);p.paragraph_format.line_spacing=1.1;p.paragraph_format.keep_together=True
        i+=1
    out=OUTPUT/(STEM+'.docx');doc.save(out)
    body=(ROOT/'phase4_draft/draft.md').read_text(encoding='utf-8').split('\n',1)[1]
    body_count=len(re.findall(r'[\u4e00-\u9fff]',body))
    counts.update({'body_han_characters':body_count,'body_nonspace_characters':len(re.sub(r'\s','',re.sub(r'\\\[.*?\\\]','',body,flags=re.S))),'docx':str(out),'markdown':str(path),'docx_sha256':digest(out),'markdown_sha256':digest(path)})
    (ROOT/'phase7_format/build_report.json').write_text(json.dumps(counts,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(counts,ensure_ascii=False))

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--probe',action='store_true');args=ap.parse_args();build(args.probe)
