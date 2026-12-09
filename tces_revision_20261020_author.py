"""Revise supported content, then apply the user's actual template COPY.

No simulations or bootstrap analyses are performed. Native OMML is immutable.
The initial content edit is separate from the C-2 template-base replacement.
"""
from tces_revision_20261020_context import ROOT,SOURCE,TEMPLATE,GUIDE,TEXT,NS,xp,sh,stream,body_count
from tces_revision_20261020_edits import EDITS,BASELINE_PARAGRAPHS,METHOD_PARAGRAPH,HEAVY_PARAGRAPHS,TABLE7_HEADERS,TABLE7_NOTE
from tces_20261020_build import fmt_run,pf,child,style,header_text
from pathlib import Path
from copy import deepcopy
from io import BytesIO
from collections import Counter
import re,json,shutil,zipfile,hashlib
from lxml import etree
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.shared import Pt,Cm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT

OUT=ROOT/'三电机共驱叶片变桨协调控制仿真研究_电工技术学报_修订套版稿_20261020.docx'
DRAFT=ROOT/'work/内容修订中间稿.docx'
TCOPY=ROOT/'inputs/《电工技术学报》论文模板_副本.docx'
MATH_RE=re.compile(r'⟪M(\d+)⟫')
CITE_RE=re.compile(r'\[(?:[1-9]|1[0-6])(?:[,，](?:[1-9]|1[0-6]))*\]')
LOG=[]

def canonical(n):return etree.tostring(n,method='c14n',exclusive=True)
def math_elements(doc):return [canonical(m) for m in xp(doc._element,'.//m:oMath')]
def plaintext(p):return ''.join(xp(p._p,'.//w:t/text()'))

def add_text(p,text,size=10,cjk='宋体',label=None):
    # Reference callouts are the only bracketed integer lists recognized here.
    for part in re.split('('+CITE_RE.pattern+')',text):
        if not part:continue
        if label and part.startswith(label):
            r=p.add_run(label);fmt_run(r,size,'黑体',bool(label.startswith('Abstract')),False)
            part=part[len(label):]
            if not part:continue
        r=p.add_run(part);fmt_run(r,size,cjk,False,False)
        if CITE_RE.fullmatch(part):
            r.font.color.rgb=RGBColor(255,0,0);r.font.superscript=True

def rebuild(p,new,maths=None,role='body'):
    assert not xp(p._p,'.//w:drawing|.//w:object'),'Never overwrite image/OLE paragraphs'
    if maths is None:
        maths=[deepcopy(c) for c in p._p if c.tag in (qn('m:oMath'),qn('m:oMathPara'))]
    markers=[int(m) for m in MATH_RE.findall(new)]
    assert markers==list(range(len(maths))),(new,markers,len(maths))
    before=[canonical(x) for m in maths for x in ([m] if m.tag==qn('m:oMath') else xp(m,'.//m:oMath'))]
    for c in list(p._p):
        if c.tag!=qn('w:pPr'):p._p.remove(c)
    size,cjk,label=(7.5,'宋体',None) if role=='note' else (10,'宋体',None)
    if role=='abstract':cjk,label='仿宋_GB2312','摘要  '
    if role=='english_abstract':label='Abstract  '
    cursor=0
    for m in MATH_RE.finditer(new):
        add_text(p,new[cursor:m.start()],size,cjk,label if cursor==0 else None)
        p._p.append(deepcopy(maths[int(m.group(1))]));cursor=m.end()
    add_text(p,new[cursor:],size,cjk,label if cursor==0 else None)
    assert [canonical(x) for x in xp(p._p,'.//m:oMath')]==before
    return p

def clone_after(p,text,maths=None,role='body'):
    e=deepcopy(p._p)
    for s in xp(e,'./w:pPr/w:sectPr'):s.getparent().remove(s)
    p._p.addnext(e);out=Paragraph(e,p._parent)
    rebuild(out,text,maths or [],role)
    return out

def style_table7(t,doc):
    widths=[.75,1.55,1.67,2.00,1.73]
    assert abs(sum(widths)-7.7)<1e-9
    twips=[round(w/2.54*1440) for w in widths];twips[-1]=4365-sum(twips[:-1])
    t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    pr=t._tbl.tblPr
    child(pr,'w:tblW',w=4365,type='dxa');child(pr,'w:tblLayout',type='fixed')
    mar=child(pr,'w:tblCellMar')
    for side,value in [('top',40),('bottom',40),('left',45),('right',45)]:child(mar,'w:'+side,w=value,type='dxa')
    bd=child(pr,'w:tblBorders')
    for side in ['top','bottom','left','right','insideH','insideV']:child(bd,'w:'+side,val='single' if side in ('top','bottom') else 'nil',sz=8,color='000000')
    for col,width in zip(t.columns,twips):col.width=width*635
    for ri,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr();child(trpr,'w:cantSplit')
        if ri==0:child(trpr,'w:tblHeader')
        for ci,c in enumerate(row.cells):
            c.width=twips[ci]*635;c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cb=child(c._tc.get_or_add_tcPr(),'w:tcBorders')
            for side in ('top','bottom','left','right'):
                active=(ri==0 and side in ('top','bottom')) or (ri==len(t.rows)-1 and side=='bottom')
                child(cb,'w:'+side,val='single' if active else 'nil',sz=8 if (ri==0 and side=='top') or ri==len(t.rows)-1 else 4,color='000000')
            for p in c.paragraphs:
                p.style=style(doc,'1');pf(p,WD_ALIGN_PARAGRAPH.CENTER,0,0,0,False,False)
                for r in p.runs:fmt_run(r,7.5,'黑体' if ri==0 else '宋体',False,False)

def fix_borders(t):
    # Cell nil borders override table borders in Word. Set all three explicitly.
    for ri,row in enumerate(t.rows):
        for c in row.cells:
            bd=child(c._tc.get_or_add_tcPr(),'w:tcBorders')
            if ri==0:
                child(bd,'w:top',val='single',sz=8,color='000000')
                child(bd,'w:bottom',val='single',sz=4,color='000000')
            if ri==len(t.rows)-1:child(bd,'w:bottom',val='single',sz=8,color='000000')

def english_edits(paras):
    result={10:stream(paras[10])[0].replace('reported capability proportions','proportions of reported drive capability')}
    result[208]=('Abstract  Three electric motors driving a common wind-turbine blade share the same pitch motion, but branch torque proportions can differ. '
      'Rotor acceleration, branch elasticity, damping and current-loop dynamics separate the commanded electromagnetic torque from the torque delivered to the blade. '
      'This study seeks to reduce actual branch-torque deviations from the proportions of reported drive capability while retaining the pitch response. '
      'A 14-state electromechanical model distinguishes allocation commands, realized electromagnetic drive torques and actual transmitted branch torques. '
      'The architecture combines an upper-level active disturbance rejection control (ADRC) motion loop, angular-momentum-based branch-torque reconstruction and constrained elastic-transmission prediction. '
      'Parameters are research assumptions rather than identified prototype parameters; actual branch torques are used only for plant integration and offline evaluation.')
    result[209]=('First, conventional motor and blade motion and current measurements, together with fixed nominal parameters, reconstruct branch torques from angular-momentum differences. '
      'An extended state observer estimates the common-motion state and total disturbance from current-derived realized electromagnetic torques. '
      'Second, torque-command bounds converted from reported positive and negative current limits are intersected with command-rate limits. '
      'The total torque request is clipped to the attainable sum interval, and the reference trajectory is reduced when the request cannot be met. '
      'Third, an 11-state nominal elastic-transmission predictor retains branch deformation, relative motion and first-order current-following lag; initial branch positions match estimated torques. '
      'A 30 ms terminal prediction enters a three-variable quadratic program (QP), with penalties on predicted allocation deviation, relative branch speed and command variation. '
      'Allocation updates every 1 ms; the plant and local current loops use a 0.1 ms integration step. Abnormal calls revert to projection onto the same feasible set. '
      'Feasibility and uniqueness require the stated bounds and positive quadratic weights; stability arguments concern the stated nominal observer and motion-loop subsystems.')
    result[210]=stream(paras[210])[0]
    result[211]=('The simulation results support the following conclusions. (1) The combination of reconstruction, terminal prediction and constrained allocation reduces mean actual branch-output deviation from the proportions of reported drive capability under the tested assumptions. '
      '(2) Allocation-layer coordination and complete-architecture tracking are assessed separately. No additional same-outer-loop tracking advantage is established, and lower RMS allocation deviation does not imply lower peak loading. '
      '(3) The evidence concerns the combined mechanism; contributions of the prediction terms, initial-state reconstruction and prediction horizon have not been isolated. '
      'The magnitude of the relative reconstruction-error component and its propagation over 30 ms remain unquantified. Algebraic cancellation along the reported proportion vector cannot substitute for that diagnosis. '
      'Static and pure-feedforward allocation were not directly compared in the same 40-pair set. Further work requires parameter identification, hardware-in-the-loop and shared-drive test-bench studies, and worst-case timing measurements of the complete embedded task. '
      'The findings concern simulated coordination, without prototype or hard real-time validation.')
    return result

def revise_content():
    d=Document(SOURCE);orig={i:p for i,p in enumerate(d.paragraphs,1)}
    oldmath=math_elements(d);oldtables=[canonical(t._tbl) for t in d.tables]
    edits=dict(EDITS);edits.update(english_edits(orig))
    for i,new in edits.items():
        p=orig[i];old=stream(p)[0]
        if new is None:new=old+'【需作者核对原文】'
        if new==old:continue
        role='abstract' if i==4 else 'english_abstract' if i in (10,208) else 'note' if i in (145,149,158,171) else 'body'
        rebuild(p,new,role=role);LOG.append({'P':i,'before':old,'after':new})
    # All baseline internal numbers are retained. Split the original long paragraph.
    before=stream(orig[92])[0];rebuild(orig[92],BASELINE_PARAGRAPHS[0]);anchor=orig[92]
    for text in BASELINE_PARAGRAPHS[1:]:anchor=clone_after(anchor,text)
    LOG.append({'P':92,'before':before,'after':'\n\n'.join(BASELINE_PARAGRAPHS)})
    clone_after(orig[82],METHOD_PARAGRAPH)
    LOG.append({'P':82,'insertion':True,'before':'','after':METHOD_PARAGRAPH})
    before=stream(orig[132])[0]
    maths=[deepcopy(x) for x in orig[132]._p if x.tag in (qn('m:oMath'),qn('m:oMathPara'))]
    assert len(maths)==1
    rebuild(orig[132],HEAVY_PARAGRAPHS[0],[])
    second=clone_after(orig[132],HEAVY_PARAGRAPHS[1],maths)
    LOG.append({'P':132,'before':before,'after':'\n\n'.join(HEAVY_PARAGRAPHS)})
    # Keep original citation descriptions when no original-paper excerpt M3 exists.
    # Split the existing literature paragraph after a complete sentence only.
    p=orig[163];s=stream(p)[0];chunks=s.split('。',2)
    if len(chunks)==3:
        rebuild(p,chunks[0]+'。');n=clone_after(p,chunks[1]+'。');clone_after(n,chunks[2])
    # Reposition existing image/caption/note blocks in numeric order at first call.
    b4=[orig[i]._p for i in range(133,137)]
    b5=[orig[i]._p for i in range(146,150)]
    b6=[orig[i]._p for i in range(168,172)]
    def insert_block_after(anchor,block):
        for e in block:
            e.getparent().remove(e);anchor.addnext(e);anchor=e
    insert_block_after(orig[131]._p,b4)
    insert_block_after(orig[132]._p,b5)
    insert_block_after(second._p,b6)
    # Replace raster payloads only for figures 5 and 6; four other payloads stay exact.
    for num,pid in [(5,146),(6,168)]:
        p=orig[pid]
        for b in xp(p._p,'.//*[@r:embed]'):
            rid,_=d.part.get_or_add_image(BytesIO((ROOT/f'figures/fig{num}.png').read_bytes()))
            b.set(qn('r:embed'),rid)
        for inline in p._p.iter('{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}inline'):
            ex=inline.find('{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent')
            ex.set('cx',str(int(Cm(7.7))));ex.set('cy',str(int(Cm(9))))
            for ext in inline.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}ext'):
                ext.set('cx',str(int(Cm(7.7))));ext.set('cy',str(int(Cm(9))))
    # New compact table 7 follows table 6, preserving all existing table numbering.
    cap=clone_after(orig[158],'表7  两批直接转矩PI训练候选统计',role='body')
    cap.style=style(d,'1');pf(cap,WD_ALIGN_PARAGRAPH.CENTER,0,2,1,True,True)
    for r in cap.runs:fmt_run(r,9,'黑体',False,False)
    en=clone_after(cap,'Tab.7  Training candidates in two direct-torque PI batches')
    pf(en,WD_ALIGN_PARAGRAPH.CENTER,0,1,1,True,True)
    for r in en.runs:fmt_run(r,9,'黑体',True,False)
    records=json.loads((ROOT/'materials/M2_table7_rows.json').read_text(encoding='utf8'))
    rows=[]
    for i,r in enumerate(records):
        kp='*' if isinstance(r['Kp'],str) else f"{r['Kp']:g}"
        rows.append(['1' if r['batch']=='phase94' else '2',f"({kp}, {r['Ki']:g})",f"{r['mean_cost']:.6f}",f"{r['RMS_Nm']:.3f}",f"{r['flagged']}/{r['n']}"+('*' if i==1 else '')])
    t=d.add_table(rows=6,cols=5)
    for row,values in zip(t.rows,[TABLE7_HEADERS]+rows):
        for c,value in zip(row.cells,values):c.text=value
    style_table7(t,d)
    en._p.addnext(t._tbl)
    note=clone_after(en,TABLE7_NOTE.replace('注：','注：批次1为原网格，批次2为低增益网格。',1),role='note');t._tbl.addnext(note._p)
    pf(note,WD_ALIGN_PARAGRAPH.JUSTIFY,0,0,3,False,False)
    for old,new in zip(oldtables,[canonical(x._tbl) for x in d.tables[:6]]):assert old==new
    assert math_elements(d)==oldmath,'Native equations must remain byte-canonical identical'
    DRAFT.parent.mkdir(exist_ok=True);d.save(DRAFT)
    (ROOT/'work/content_changes.json').write_text(json.dumps(LOG,ensure_ascii=False,indent=2),encoding='utf8')
    return d

def apply_template_copy(content):
    # Template is the physical package base, not a recreated lookalike.
    TCOPY.parent.mkdir(exist_ok=True);shutil.copy2(TEMPLATE,TCOPY)
    doc=Document(TCOPY);base=deepcopy(doc.sections[0]._sectPr)
    body=doc._element.body
    for x in list(body):body.remove(x)
    used={s.style_id for s in doc.styles};mapping={}
    for ps in xp(content._element,'.//w:pStyle'):
        sid=ps.get(qn('w:val'));assert sid in used,('Unmapped template style',sid);mapping[sid]=sid
    # Clear inherited character expansion and inherited equation tabs only.
    for sid in ('1','49','5','55','52','53'):
        st=style(doc,sid);child(st.element.get_or_add_rPr(),'w:spacing',val=0)
    style(doc,'55').paragraph_format.tab_stops.clear_all()
    # Source role formatting is intentional: red citations, equations, figures,
    # compact headings and the new actual-template font mapping remain explicit.
    relmap={}
    for rid,rel in content.part.rels.items():
        if rel.reltype==RT.IMAGE:relmap[rid]=doc.part.get_or_add_image(BytesIO(rel.target_part.blob))[0]
        elif rel.is_external:relmap[rid]=doc.part.relate_to(rel.target_ref,rel.reltype,is_external=True)
    # Reuse the real template's first/default/even header relationships.
    refheaders=[deepcopy(x) for x in base.findall(qn('w:headerReference'))]
    footerids=[]
    for typ in ('default','even','first'):
        from docx.parts.hdrftr import FooterPart
        part=FooterPart.new(doc.part.package)
        rid=doc.part.relate_to(part,RT.FOOTER);footerids.append((typ,rid))
    nsections=0
    for original in content._element.body:
        e=deepcopy(original)
        for node in e.iter():
            for attr in (qn('r:embed'),qn('r:link'),qn('r:id')):
                if node.get(attr) in relmap:node.set(attr,relmap[node.get(attr)])
        sects=([e] if e.tag==qn('w:sectPr') else xp(e,'.//w:sectPr'))
        for sp in sects:
            nsections+=1
            for name in ('headerReference','footerReference','pgSz','pgMar','docGrid'):
                for x in sp.findall(qn('w:'+name)):sp.remove(x)
            # Section geometry follows the provided template exactly, not the old MD.
            for x in refheaders:sp.insert(0,deepcopy(x))
            for typ,rid in footerids:
                x=OxmlElement('w:footerReference');x.set(qn('w:type'),typ);x.set(qn('r:id'),rid);sp.insert(len(refheaders),x)
            for name in ('pgSz','pgMar','docGrid'):
                x=base.find(qn('w:'+name))
                if x is not None:sp.append(deepcopy(x))
            # Enforce spec order; same original 1/2/1 columns and break behavior.
            order=['headerReference','footerReference','footnotePr','endnotePr','type','pgSz','pgMar','paperSrc','pgBorders','lnNumType','pgNumType','cols','formProt','vAlign','noEndnote','titlePg','textDirection','bidi','rtlGutter','docGrid','printerSettings']
            for x in sorted(list(sp),key=lambda n:order.index(etree.QName(n).localname) if etree.QName(n).localname in order else 99):sp.append(x)
        body.append(e)
    assert nsections==3
    header_text(doc)
    # Template headers with sample text are unreachable and removed from the package.
    referenced={n.get(qn('r:id')) for n in xp(doc._element,'.//w:headerReference|.//w:footerReference')}
    usedimages={n.get(qn('r:embed')) for n in xp(doc._element,'.//*[@r:embed]')}
    for rid,rel in list(doc.part.rels.items()):
        if (rel.reltype in (RT.HEADER,RT.FOOTER) and rid not in referenced) or (rel.reltype==RT.IMAGE and rid not in usedimages):doc.part.drop_rel(rid)
    # Remove template sample annotations and private review baggage, not live content.
    for node in xp(doc._element,'.//w:commentRangeStart|.//w:commentRangeEnd|.//w:commentReference|.//w:footnoteReference|.//w:endnoteReference'):
        node.getparent().remove(node)
    for rid,rel in list(doc.part.rels.items()):
        if rel.reltype.endswith(('/comments','/footnotes','/endnotes')):doc.part.drop_rel(rid)
    for t in doc.tables:fix_borders(t)
    doc.core_properties.title='三电机共驱叶片变桨协调控制仿真研究'
    doc.core_properties.author='庄云龙';doc.core_properties.subject='依据审查意见精修并套用电工技术学报模板副本'
    doc.core_properties.comments=''
    # All native equations must be identical before and after template application.
    assert math_elements(doc)==math_elements(content)
    doc.save(OUT)
    (ROOT/'work/template_style_mapping.json').write_text(json.dumps(mapping,ensure_ascii=False,indent=2),encoding='utf8')
    return doc

def main():
    expected=json.loads((ROOT/'input_inventory.json').read_text(encoding='utf8'))
    assert sh(SOURCE)==expected['source']['sha256'] and sh(TEMPLATE)==expected['template']['sha256']
    for p in (SOURCE,GUIDE,TEXT):
        target=ROOT/'inputs'/p.name;target.parent.mkdir(exist_ok=True);shutil.copy2(p,target)
    d=apply_template_copy(revise_content())
    print(json.dumps({'output':str(OUT),'body_Han':body_count(d),'math':len(math_elements(d)),'tables':len(d.tables),'images':len(d.inline_shapes),'paragraphs':len(d.paragraphs),'template_original_unchanged':sh(TEMPLATE)==expected['template']['sha256'],'source_original_unchanged':sh(SOURCE)==expected['source']['sha256']},ensure_ascii=False))

if __name__=='__main__':main()
