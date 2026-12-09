"""Execute the supplied 5000-character compression without rewriting OMML."""
from pathlib import Path
from copy import deepcopy
from collections import Counter
from io import BytesIO
from difflib import SequenceMatcher
import json,re,hashlib,zipfile,sys
from lxml import etree
from docx import Document
from docx.text.paragraph import Paragraph
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt,Mm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from compress_20261019_prose import TEXT,CAPTIONS,TARGETS

BASE=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015')
ROOT=BASE/'五千字压缩与单栏图表_20261019';SOURCE=BASE/'分阶段方案修订_20261019'
INV=json.loads((ROOT/'source_inventory.json').read_text(encoding='utf8'))
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}
helper=SOURCE/'apply_staged_revision.py'
H={'__file__':str(helper),'__name__':'retained_helpers'}
exec(compile(helper.read_text(encoding='utf8').split('TERMS =')[0],str(helper),'exec'),H)
update=H['update'];canon=H['canon'];model=H['content_model']
def xp(node,path):return etree.XPath(path,namespaces=NS)(node)
def text(node):return ''.join(x.text or '' for x in node.iter() if x.tag in {qn('w:t'),qn('m:t')})
def ordinary(node):return ''.join(x.text or '' for x in node.iter(qn('w:t')))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def norm(s):return re.sub(r'\s+','',s).replace('（','(').replace('）',')').lower()
def rm(node):node.getparent().remove(node)
def prop(parent,key,value):
    x=parent.find(qn('w:'+key))
    if x is None:x=OxmlElement('w:'+key);parent.append(x)
    x.set(qn('w:val'),str(value));return x
ORDERS={
 'tblPr':'tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook tblCaption tblDescription tblPrChange'.split(),
 'trPr':'cnfStyle divId gridBefore gridAfter wBefore wAfter cantSplit trHeight tblHeader tblCellSpacing jc hidden ins del trPrChange'.split(),
 'tcPr':'cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign hideMark headers cellIns cellDel cellMerge tcPrChange'.split(),
 'sectPr':'headerReference footerReference footnotePr endnotePr type pgSz pgMar paperSrc pgBorders lnNumType pgNumType cols formProt vAlign noEndnote titlePg textDirection bidi rtlGutter docGrid printerSettings sectPrChange'.split()}
def normalize_property_order(document):
    for name,order in ORDERS.items():
        rank={qn('w:'+n):i for i,n in enumerate(order)}
        for parent in document._element.iter(qn('w:'+name)):
            # Tables / sections contain no equation nodes. Stable sorting keeps
            # multiple header or footer references in their original order.
            children=list(parent)
            for ch in children:parent.remove(ch)
            for ch in sorted(children,key=lambda c:rank.get(c.tag,999)):parent.append(ch)
def format_run(r,size=9,head=False):
    r.font.name='Times New Roman';r.font.size=Pt(size);r.font.bold=False
    rp=r._r.get_or_add_rPr();fonts=rp.find(qn('w:rFonts'))
    if fonts is None:fonts=OxmlElement('w:rFonts');rp.insert(0,fonts)
    for k,v in [('ascii','Times New Roman'),('hAnsi','Times New Roman'),('eastAsia','黑体' if head else '宋体')]:fonts.set(qn('w:'+k),v)
def cell_write(c,s,head=False):
    p=c.paragraphs[0]
    for ch in list(p._p):
        if ch.tag!=qn('w:pPr'):p._p.remove(ch)
    for part_i,part in enumerate(s.split('\n')):
        if part_i:p.add_run().add_break()
        format_run(p.add_run(part),9,head)
    for extra in c.paragraphs[1:]:rm(extra._p)
    p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    pf=p.paragraph_format;pf.first_line_indent=Pt(0);pf.left_indent=Pt(0);pf.right_indent=Pt(0)
    pf.space_before=Pt(0);pf.space_after=Pt(0);pf.line_spacing=1
    pf.keep_with_next=False;pf.keep_together=True;pf.widow_control=False
    c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
    return p

TABLES={
2:([22,15,23,20],['策略','角度RMSE/°','比例偏差\nRMS/(N·m)','峰值转矩/\n(kN·m)'],[
 ['主从PI','0.140 470','816.785','49.927'],['偏差耦合','0.110 199','2 972.751','57.398'],['转矩均衡PI','0.172 606','2 878.050','50.268'],['静态分配','0.064 589','1 196.603','57.205'],['动态分配','0.064 585','800.742','58.093']]),
3:([15,22,22,21],['工况','静态RMS/\n(N·m)','动态RMS/\n(N·m)','差值/\n(N·m)'],[
 ['正常','787.425','447.609','−339.816'],['降额','1 220.607','739.916','−480.690'],['重载','1 691.581','1 333.847','−357.734'],['上报延迟','1 086.800','681.598','−405.202']]),
4:([27,23,30],['策略','角度RMSE/°','比例偏差RMS/\n(N·m)'],[
 ['动态分配','0.062 598','783.951'],['零增益抗饱和','0.062 601','1 149.729'],['无积分纯前馈','0.062 601','1 140.701']]),
5:([18,18,32,12],['比较\n(A−B)','指标','平均差\n（95%区间）','劣化数\n/40'],[
 ['动态−前馈','比例偏差\n/(N·m)','−356.750\n(−422.606～−292.461)','0'],
 ['动态−前馈','角度\n/(10⁻⁶°)','−3.151\n(−9.689～4.484)','11'],
 ['前馈−零增益','比例偏差\n/(N·m)','−9.028\n(−16.192～−3.434)','9'],
 ['动态−零增益','比例偏差\n/(N·m)','−365.778\n(−430.535～−302.223)','0']]),
6:([22,14,14,16,14],['策略','瞬时超限\n/A','窗外超限\n/A','积分\n/(A·s)','P95/ms'],[
 ['主从PI','0.229','0.229','0.007 2','—'],['偏差耦合','10.913','0.287','0.010 0','—'],['转矩均衡PI','1.897','0.283','0.007 2','—'],['静态分配','0.307','0.307','0.009 0','0.998'],['动态分配','0.307','0.307','0.009 1','0.919']])}

def drive_text(s):
    # Journal-specific thousands grouping only; no number values change.
    s=re.sub(r'(?<=\d)[ \u00a0\u202f](?=\d)', '',s)
    s=s.replace('Permanent Magnet Synchronous Motor','permanent magnet synchronous motor').replace('Proportional Integral Control','proportional integral control').replace('Space Vector Pulse Width Modulation','space vector pulse width modulation').replace('Zero Order Hold','zero order hold').replace('Quadratic Programming','quadratic programming').replace('Hardware-in-the-Loop','hardware-in-the-loop').replace('Active Disturbance Rejection Control','active disturbance rejection control').replace('Extended State Observer','extended state observer').replace('Root Mean Square Error','root mean square error').replace('Root Mean Square','root mean square')
    s=re.sub(r'^(\()([123])(\))',r'（\2）',s)
    return s

def table_style(t,widths):
    t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    pr=t._tbl.tblPr
    for tag in ('tblW','tblLayout','tblBorders','tblCellMar','tblInd'):
        for el in list(pr.findall(qn('w:'+tag))):pr.remove(el)
    w=OxmlElement('w:tblW');w.set(qn('w:type'),'dxa');w.set(qn('w:w'),str(round(sum(widths)*1440/25.4)));pr.insert(0,w)
    lay=OxmlElement('w:tblLayout');lay.set(qn('w:type'),'fixed');pr.append(lay)
    bor=OxmlElement('w:tblBorders')
    for name in ('top','left','bottom','right','insideH','insideV'):
        el=OxmlElement('w:'+name);el.set(qn('w:val'),'single' if name in ('top','bottom') else 'nil')
        if name in ('top','bottom'):el.set(qn('w:sz'),'8');el.set(qn('w:color'),'000000')
        bor.append(el)
    pr.append(bor);mar=OxmlElement('w:tblCellMar')
    for name,num in [('top',24),('bottom',24),('left',30),('right',30)]:
        el=OxmlElement('w:'+name);el.set(qn('w:w'),str(num));el.set(qn('w:type'),'dxa');mar.append(el)
    pr.append(mar)
    for k,col in enumerate(t.columns):col.width=Mm(widths[k])
    for j,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr()
        if j==0:prop(trpr,'tblHeader','1')
        prop(trpr,'cantSplit','1')
        for i,c in enumerate(row.cells):
            c.width=Mm(widths[i]);cp=c._tc.get_or_add_tcPr()
            for pp in c.paragraphs:pp.paragraph_format.keep_with_next=(j<len(t.rows)-1)
            for bb in list(cp.findall(qn('w:tcBorders'))):cp.remove(bb)
            if j==0:
                bb=OxmlElement('w:tcBorders');z=OxmlElement('w:bottom');z.set(qn('w:val'),'single');z.set(qn('w:sz'),'4');z.set(qn('w:color'),'000000');bb.append(z);cp.append(bb)

def insert_note_after(node,doc,s):
    pxml=OxmlElement('w:p');node.addnext(pxml);p=Paragraph(pxml,doc._body)
    r=p.add_run(s);format_run(r,9);p.paragraph_format.space_after=Pt(1);p.paragraph_format.space_before=Pt(1)
    p.paragraph_format.line_spacing=1;p.paragraph_format.first_line_indent=Pt(0)
    p.paragraph_format.keep_with_next=False;p.paragraph_format.keep_together=False
    return p

def set_section(p,template,num):
    se=deepcopy(template);cols=se.find(qn('w:cols'))
    if cols is None:cols=OxmlElement('w:cols');se.append(cols)
    cols.set(qn('w:num'),str(num))
    for col in list(cols):cols.remove(col)
    typ=se.find(qn('w:type'))
    if typ is None:typ=OxmlElement('w:type');se.insert(0,typ)
    typ.set(qn('w:val'),'continuous')
    p._p.get_or_add_pPr().append(se)

def run_one(journal):
    journal_code='ateee' if journal=='电工电能新技术' else 'drive'
    info=INV[journal];src=Path(info['file']);doc=Document(src);oldroot=etree.fromstring(doc._element.xml.encode())
    old_math=Counter(canon(x) for x in xp(oldroot,'.//m:oMath'))
    old_eq=[text(x) for x in oldroot if False]
    ph_before=re.findall(r'【待作者[^】]*】',text(oldroot))
    old_tables=list(doc.tables);allp=list(doc.paragraphs);mother=INV['电工电能新技术']['paragraphs']
    bynorm={norm(r['stream']):allp[r['index']] for r in info['paragraphs'] if r['stream']}
    pmap={}
    for r in mother:
        key=norm(r['stream'])
        if not key:continue
        if key in bynorm:pmap[r['pid']]=bynorm[key]
    if journal_code=='drive':
        pmap['P160']=next(p for p in allp if p.text.startswith('5  讨论与结论'))
        pmap['P169']=next(p for p in allp if p.text.startswith('5.3'))
    images=[allp[r['index']] for r in info['paragraphs'] if r['image']]
    for pid,p in zip(('P019','P033','P123','P131','P136','P145'),images):pmap[pid]=p
    modifications=[]
    for pid,new in (TEXT|CAPTIONS).items():
        p=pmap[pid]
        oldstream=model(p)[2]
        # Preserve the exact timing placeholder, including its original table number.
        target=drive_text(new) if journal_code=='drive' else new
        if not target:
            assert not xp(p._p,'.//m:oMath|.//w:drawing');rm(p._p)
        else:update(p,target)
        modifications.append({'mother_pid':pid,'before':oldstream,'after':target,'action':'delete_and_merge' if not target else 'compress_or_caption'})
    # Table 1: retain the exact 13 inline math objects in their original sequence.
    labels=['极对数','相电阻','电感','磁链','减速比','电机','叶片','刚度、阻尼','母线电压、电流']
    vals=['3','0.031 4','3.551、3.723','0.305 1','600','0.06、0.002','100 000、3 000','2×10⁷、2×10⁵','200、80']
    units=['—','Ω','mH','Wb','—','kg·m²；N·m·s/rad','kg·m²；N·m·s/rad','N·m/rad；N·m·s/rad','V；A（相峰值）']
    t=old_tables[0]
    for idx,row in enumerate(t.rows):
        if idx==0:
            for c,s in zip(row.cells[:3],['参数','名义值','单位']):cell_write(c,s,True)
        else:
            p=row.cells[0].paragraphs[0];st=model(p)[2];marks=re.findall(r'⟪M\d+⟫',st)
            tail='、'.join(marks)
            update(p,labels[idx-1]+tail)
            pf=p.paragraph_format;pf.first_line_indent=Pt(0);pf.space_before=Pt(0);pf.space_after=Pt(0);pf.line_spacing=1;pf.keep_with_next=False;pf.keep_together=True
            p.alignment=WD_ALIGN_PARAGRAPH.CENTER
            for r in p.runs:format_run(r,9)
            cell_write(row.cells[1],drive_text(vals[idx-1]) if journal_code=='drive' else vals[idx-1]);cell_write(row.cells[2],units[idx-1])
        # Remove only the non-mathematical explanation column.
        rm(row.cells[3]._tc)
    rm(t._tbl.tblGrid.gridCol_lst[-1])
    widths=[27,24,29] if journal_code=='ateee' else [26,23,28]
    table_style(t,widths)
    insert_note_after(t._tbl,doc,'注：电感由58 Hz电抗折算；磁链按线电压有效值反电动势假设折算，其余为仿真或研究设定值。')
    # Drop the grouping table; its counts have moved to Section 3.2.
    assert not xp(old_tables[1]._tbl,'.//m:oMath');rm(old_tables[1]._tbl)
    for n,oldtable in zip(range(2,7),old_tables[2:]):
        widths,heads,rows=TABLES[n]
        factor=(77/80 if journal_code=='drive' else 1)
        widths=[x*factor for x in widths]
        if journal_code=='drive' and n==6:widths=[19.5,14.5,14.5,15,13.5]
        new=doc.add_table(rows=1+len(rows),cols=len(heads))
        for rr,vals_row in enumerate([heads]+rows):
            for c,s in zip(new.rows[rr].cells,vals_row):cell_write(c,drive_text(s) if journal_code=='drive' else s,rr==0)
        table_style(new,widths)
        for row in new.rows[:-1]:
            for c in row.cells:
                for p in c.paragraphs:p.paragraph_format.keep_with_next=True
        oldtable._tbl.addprevious(new._tbl);rm(oldtable._tbl)
        if n==3 and journal_code=='ateee':
            # Keep the long angle-value note with its table. Move the nearby
            # reconstruction discussion forward to fill the preceding tail.
            for c in new.rows[-1].cells:
                for pp in c.paragraphs:pp.paragraph_format.keep_with_next=True
            pmap['P119']._p.addnext(pmap['P127']._p)
        if n==4:
            table4_node=new._tbl
            table4_note=insert_note_after(new._tbl,doc,'注：每种策略40组，均有效且无异常。')
        if n==5:insert_note_after(new._tbl,doc,'注：有限配对均为40/40；角度行整体按10⁻⁶°缩放，区间与均值使用同一单位。')
    # Interleave the compact Fig.6 with adjacent text to fill the column tail.
    # Its first reference remains in 4.2; the figure is placed after the short
    # 4.3 comparison rather than forcing two tall figure groups consecutively.
    # Put the two 4.2 narrative comparisons together. The heavy-operation
    # paragraph fills the short tail that cannot hold the whole Fig.4 group.
    pmap['P130']._p.addnext(pmap['P135']._p)
    anchor=pmap['P141']._p
    for node in (pmap['P143']._p,pmap['P144']._p,table4_node,table4_note._p):
        anchor.addnext(node);anchor=node
    anchor=pmap['P142']._p
    for pid in ('P145','P146','P147','P148'):
        node=pmap[pid]._p;anchor.addnext(node);anchor=node
    # Use the original image relationships; replace only their image payloads.
    media={};dimensions=[]
    for n,p in enumerate(images,1):
        relid=xp(p._p,'.//a:blip')[0].get(qn('r:embed'))
        part=doc.part.related_parts[relid]
        img=ROOT/'figures'/journal_code/f'fig{n}.png';media[str(part.partname).lstrip('/')]=img.read_bytes()
        w=68 if journal_code=='ateee' else 77;h=[55,65,50,65,85,85][n-1]
        cx=round(w*36000);cy=round(h*36000)
        for ext in xp(p._p,'.//wp:extent|.//a:xfrm/a:ext'):ext.set('cx',str(cx));ext.set('cy',str(cy))
        pf=p.paragraph_format;pf.space_before=Pt(2);pf.space_after=Pt(0);pf.line_spacing=1
        pf.first_line_indent=Pt(0);pf.keep_with_next=True;pf.keep_together=True;p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        dimensions.append({'figure':n,'width_mm':w,'height_mm':h})
    # Remove all internal one-column switches and preserve template page geometry.
    sections=[deepcopy(s._sectPr) for s in doc.sections]
    front=sections[0]
    body=next(s for s in sections if s.find(qn('w:cols')) is not None and s.find(qn('w:cols')).get(qn('w:num'))=='2')
    final=deepcopy(sections[-1])
    for p in doc.paragraphs:
        for se in xp(p._p,'./w:pPr/w:sectPr'):rm(se)
    for se in xp(doc._element,'./w:body/w:sectPr'):rm(se)
    body_start=pmap['P007'] if journal_code=='ateee' else pmap['P008']
    current_ps=list(doc.paragraphs);bi=[p._p for p in current_ps].index(body_start._p)
    before=next(p for p in reversed(current_ps[:bi]) if p.text.strip())
    set_section(before,front,1)
    if journal_code=='ateee':set_section(pmap['P198'],body,2);num=1
    else:num=2
    cols=final.find(qn('w:cols'));cols.set(qn('w:num'),str(num))
    for c in list(cols):cols.remove(c)
    doc._element.body.append(final)
    # Empty paragraphs were only old section switches; no padding is inserted.
    for p in list(doc.paragraphs):
        if not text(p._p).strip() and not xp(p._p,'.//w:drawing|.//m:oMath|.//w:object|./w:pPr/w:sectPr'):
            rm(p._p)
    # Keep headings with their following material, but allow body and long notes
    # to flow so they cannot drag an entire figure cluster to the next column.
    for pid,p in pmap.items():
        if p._p.getparent() is None:continue
        if pid in TEXT and TEXT[pid]:
            pf=p.paragraph_format;pf.keep_with_next=False;pf.keep_together=False;pf.widow_control=True
            pf.line_spacing=1;pf.space_before=Pt(0);pf.space_after=Pt(0)
        if pid in CAPTIONS:
            pf=p.paragraph_format;pf.space_before=Pt(1);pf.space_after=Pt(1);pf.line_spacing=1
            pf.first_line_indent=Pt(0);pf.keep_together=True
            is_note=CAPTIONS[pid].startswith('注：');pf.keep_with_next=not is_note
            if is_note:pf.keep_together=False
            if pid=='P122':pf.keep_together=True
        if re.match(r'^\d(?:\.\d)?\s{2}',p.text):
            p.paragraph_format.keep_with_next=True;p.paragraph_format.keep_together=True
        if re.match(r'^\d\.\d\s',p.text):
            value=p.text;m=re.match(r'^(\d\.\d)(\s+)(.*)',value)
            if m:
                # Numerals are bold TNR; the Chinese heading is regular Heiti.
                for r in list(p._p.findall(qn('w:r'))):p._p.remove(r)
                a=p.add_run(m[1]+m[2]);format_run(a,10.5,True);a.font.bold=True
                b=p.add_run(m[3]);format_run(b,10.5,True);b.font.bold=False
    for p in doc.paragraphs:
        if re.match(r'^参考文献',p.text):
            p.paragraph_format.page_break_before=False
            p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(2)
    # Front matter uses natural single spacing; inherited 15.6-pt minimum
    # spacing made the small-font English abstract needlessly tall.
    for p in doc.paragraphs:
        if p._p is body_start._p:break
        p.paragraph_format.line_spacing=1
    if journal_code=='drive':
        # Remove the inherited title/author padding, keeping every font size.
        for i,before_pt in ((0,6),(1,4),(2,0),(3,5)):
            doc.paragraphs[i].paragraph_format.space_before=Pt(before_pt)
        # Preserve the classification line's existing tab alignment and fields.
        # Close the last text section so Word balances its final two columns.
        last=doc.paragraphs[-1]
        set_section(last,body,2)
    # Retain each journal's existing front matter and reference typography.
    out=ROOT/f'三电机共驱叶片变桨协调控制仿真研究_{journal}_五千字紧凑单栏图表稿_20261019.docx'
    normalize_property_order(doc)
    buf=BytesIO();doc.save(buf)
    # Preserve every non-target package member byte-for-byte from the user file.
    with zipfile.ZipFile(src) as zin,zipfile.ZipFile(BytesIO(buf.getvalue())) as edited,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            payload=edited.read('word/document.xml') if item.filename=='word/document.xml' else media.get(item.filename,zin.read(item.filename))
            zout.writestr(item,payload)
    check=Document(out);root=etree.fromstring(check._element.xml.encode())
    newmath=Counter(canon(x) for x in xp(root,'.//m:oMath'))
    assert old_math==newmath,(journal,'OMML changed')
    assert [canon(x) for x in xp(oldroot,'.//m:oMath')]==[canon(x) for x in xp(root,'.//m:oMath')], 'OMML order changed'
    assert Counter(ph_before)==Counter(re.findall(r'【待作者[^】]*】',text(root))), 'Placeholder drift'
    assert len(check.tables)==6 and len(xp(root,'.//w:drawing'))==6
    assert [s._sectPr.find(qn('w:cols')).get(qn('w:num')) for s in check.sections]==(['1','2','1'] if journal_code=='ateee' else ['1','2','2'])
    citations=H['citation_audit'](root,etree.fromstring(check.styles.element.xml.encode()))
    results={'journal':journal,'source':str(src),'source_sha256':sha(src),'output':str(out),'sha256':sha(out),'OMML_before':sum(old_math.values()),'OMML_after':sum(newmath.values()),'OMML_multiset_identical':True,'placeholder_strings_identical':True,'placeholders':ph_before,'tables':6,'figures':dimensions,'sections':[s._sectPr.find(qn('w:cols')).get(qn('w:num')) for s in check.sections],'citations':citations,'changes':modifications}
    (ROOT/f'{journal_code}_edit_manifest.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({k:results[k] for k in ('journal','output','OMML_after','tables','sections','citations')},ensure_ascii=False))
    return results

if __name__=='__main__':
    for journal in (sys.argv[1:] or ('电工电能新技术','电气传动')):run_one(journal)
