"""TCES template layout, retaining native equations and image payloads."""
from tces_20261020_inventory import ROOT,SOURCE,TEMPLATE,RULE,NS,xp,sh,stream
from pathlib import Path
from copy import deepcopy
from io import BytesIO
import json,re,zipfile,hashlib,sys
from lxml import etree
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table
from docx.shared import Pt,Cm,RGBColor,Twips
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_BREAK,WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.section import WD_SECTION_START

sys.stdout.reconfigure(encoding='utf8')
OUT=ROOT/'三电机共驱叶片变桨协调控制仿真研究_电工技术学报_模板重排稿_20261020.docx'
TITLE='三电机共驱叶片变桨协调控制仿真研究'
ETITLE='Simulation Study on Coordinated Pitch Control of Three Motors Driving a Common Blade'
AFFIL='（湖南工程学院 电气与信息工程学院  湘潭  411100）'
EAFFIL='(School of Electrical and Information Engineering  Hunan Institute of Engineering  Xiangtan  411100  China)'
CNAB='为减小三电机共驱同一叶片时实际支路转矩相对上报能力分配比例的动态偏差，建立保留电流、柔性传动与叶片运动的14状态机电耦合模型。利用角动量差在线重构支路转矩，上层自抗扰运动环给出总转矩指令，下层将30 ms柔性传动终点预测嵌入三变量二次规划，在幅值、变化率和总和等式约束下完成动态分配。四类工况的200组配对仿真中，相对同外环静态分配，实际比例偏差均方根均值下降33.08%，平均差为−395.861 N·m，95%置信区间为[−425.496，−366.691] N·m；独立40组对照中，相对无积分纯前馈分配的平均差为−356.750 N·m。两组角度跟踪差区间均跨零，不能确认额外跟踪优势。结果在所设参数及工况下支持实际支路按上报能力比例出力的协调收益。'
KEYS='电动变桨  多电机协调控制  柔性传动  支路转矩  受约束分配'
EKEYS='Electric pitch control, multi-motor coordinated control, elastic transmission, branch torque, constrained allocation'
ENAB=('Actual branch torques can deviate from reported capability proportions when three motors drive a common blade through elastic branches. '
      'A 14-state electromechanical model retains stator currents, elastic transmission and blade motion. Branch torques are reconstructed from angular-momentum differences. '
      'An upper-level active disturbance rejection control motion loop supplies the total torque command, while a three-variable quadratic program uses a 30 ms terminal prediction to allocate torque under magnitude, rate and sum constraints. '
      'Across 200 paired simulations covering four operating conditions, dynamic allocation reduces the mean root mean square actual allocation deviation by 33.08% relative to static allocation with the same outer loop. '
      'The mean paired difference is −395.861 N·m, with a 95% confidence interval of [−425.496, −366.691] N·m. '
      'An independent 40-pair comparison gives a mean difference of −356.750 N·m relative to pure-feedforward allocation without allocation integral or back-calculation states. '
      'The angle-tracking difference intervals cross zero in both comparisons, so an additional tracking advantage is not established. '
      'The results support improved actual branch-output coordination relative to reported capability proportions within the assumed model and tested operating conditions.')
EXT=[
('Three electric motors driving a common wind-turbine blade share the same pitch motion but need not transmit torque in the same proportions. '
 'Rotor acceleration, branch elasticity, damping and current-loop dynamics separate commanded electromagnetic torque from the torque delivered to the blade. '
 'Parameter mismatch and changes in reported drive capability can therefore produce allocation deviations even when the sum of commanded torques is feasible. '
 'The control objective considered here is to reduce actual blade-side branch-torque deviations from the reported capability proportions while retaining the required pitch response. '
 'A 14-state electromechanical model distinguishes the allocation commands, realized electromagnetic drive torques and actual transmitted branch torques. '
 'The proposed architecture combines an upper-level active disturbance rejection control (ADRC) motion loop with angular-momentum-based branch-torque reconstruction and constrained elastic-transmission prediction. '
 'The model parameters are research assumptions rather than identified parameters of a physical prototype, and actual branch torques are reserved for plant integration and offline evaluation.'),
('Firstly, motor and blade position, speed and current measurements are used with fixed nominal parameters to reconstruct the branch torques from angular-momentum differences. '
 'The upper-level extended state observer estimates the common-motion state and total disturbance using current-derived realized electromagnetic torques. '
 'Secondly, reported positive and negative current limits are converted into torque-command bounds and intersected with command-rate limits. '
 'The total torque request is clipped to the attainable sum interval, and the reference trajectory is dynamically reduced when the request cannot be met. '
 'Thirdly, an 11-state nominal elastic-transmission predictor includes branch deformation, relative motion and first-order current-following lag. '
 'Its initial branch positions are reconstructed to match the estimated torques. A 30 ms terminal prediction enters a three-variable quadratic program (QP) penalizing predicted allocation deviation, relative branch speed and command variation. '
 'Finally, the allocation is updated every 1 ms, while the full plant and local current loops are integrated with a 0.1 ms step. '
 'Abnormal allocation calls fall back to projection onto the same feasible set. Feasibility and uniqueness follow under the stated bounds and positive quadratic weights; the observer and motion-loop stability arguments apply to their stated nominal subsystems.'),
('The main comparison contains 200 paired parameter-perturbation samples, with 50 samples in each of four operating conditions: normal operation, capability derating, heavy-load derating and delayed reporting. '
 'All paired strategies use the same plant parameters, events and measurement-noise realizations. Dynamic and static allocation share the same upper motion loop and reference reduction. '
 'Their mean root mean square (RMS) actual torque-allocation deviations are 800.742 and 1 196.603 N·m, respectively, a reduction of 33.08%. '
 'The mean dynamic-minus-static difference is −395.861 N·m, with a 95% confidence interval of [−425.496, −366.691] N·m. '
 'An independent 40-pair comparison with pure-feedforward allocation gives −356.750 N·m and [−422.606, −292.461] N·m. '
 'The corresponding pitch-angle root mean square error (RMSE) difference intervals cross zero; these intervals do not establish equivalence. '
 'Relative to the capability-projected master-slave proportional-integral baseline, the complete architecture reduces mean angle RMSE by 54.02%, whereas the torque-allocation difference interval crosses zero. '
 'Dynamic allocation has a mean peak branch torque of 58.093 kN·m, compared with 57.205 kN·m for static allocation. '
 'Both have a maximum instantaneous current-limit excess of approximately 0.307 A. The largest trajectory-level solver-time P95 is 0.919 ms for dynamic allocation on desktop MATLAB, covering the measured QP core rather than the complete control task.'),
('The following conclusions can be drawn from the simulation analysis. (1) The combined reconstruction, terminal prediction and constrained allocation reduces average actual branch-output deviation from the reported capability proportions under the tested assumptions. '
 '(2) The results distinguish the allocation-layer coordination benefit from the tracking benefit of the complete architecture. They neither demonstrate an additional same-outer-loop tracking advantage nor imply that peak loading decreases with the RMS allocation deviation. '
 '(3) The available evidence evaluates the combined mechanism. Separate contributions of the prediction terms, initial-state reconstruction and prediction horizon remain to be quantified. '
 'The magnitude and prediction-window propagation of the relative reconstruction-error component also require diagnosis; the algebraic cancellation of an error component along the reported proportion vector is insufficient by itself. '
 'Further work should identify electromechanical parameters, examine hardware-in-the-loop and shared-drive test-bench behavior, and measure worst-case execution time for the complete embedded control task. '
 'The current conclusions concern simulated coordination and do not constitute prototype performance or hard real-time validation.')]

def child(parent,tag,**attrs):
    x=parent.find(qn(tag))
    if x is None:x=OxmlElement(tag);parent.append(x)
    for k,v in attrs.items():x.set(qn('w:'+k),str(v))
    return x

def fmt_run(r,size=10,cjk='宋体',bold=None,italic=None):
    r.font.name='Times New Roman';r.font.size=Pt(size)
    rf=r._r.get_or_add_rPr().get_or_add_rFonts()
    child(r._r.get_or_add_rPr(),'w:spacing',val=0)
    for key,value in [('ascii','Times New Roman'),('hAnsi','Times New Roman'),('cs','Times New Roman'),('eastAsia',cjk)]:rf.set(qn('w:'+key),value)
    # Remove font-theme overrides which can supersede the explicit CJK font.
    for a in list(rf.attrib):
        if 'Theme' in a:del rf.attrib[a]
    if bold is not None:r.bold=bold
    if italic is not None:r.italic=italic

def pf(p,align=WD_ALIGN_PARAGRAPH.JUSTIFY,first=20,before=0,after=0,keep=False,next=False):
    f=p.paragraph_format
    for name in ('left_indent','right_indent'):setattr(f,name,Pt(0))
    f.first_line_indent=Pt(first);f.space_before=Pt(before);f.space_after=Pt(after);f.line_spacing=1
    f.keep_together=keep;f.keep_with_next=next;f.page_break_before=False;f.widow_control=True
    p.alignment=align
    pr=p._p.get_or_add_pPr()
    for n in ('tabs','numPr','pBdr','framePr'):
        x=pr.find(qn('w:'+n))
        if x is not None:pr.remove(x)
    # Direct character-count indents would otherwise override point values.
    ind=pr.find(qn('w:ind'))
    if ind is not None:
        for a in list(ind.attrib):
            if a.endswith(('Chars','hanging')):del ind.attrib[a]
    child(pr,'w:snapToGrid',val='0')
    spacing=pr.find(qn('w:spacing'))
    if spacing is not None:
        for a in list(spacing.attrib):
            if a.endswith(('beforeLines','afterLines','beforeAutospacing','afterAutospacing')):del spacing.attrib[a]

def style(doc,sid):return next(s for s in doc.styles if s.style_id==sid)
def newp(doc,text='',sid='1',size=10,cjk='宋体',align=WD_ALIGN_PARAGRAPH.JUSTIFY,first=20,before=0,after=0,keep=False,next=False):
    p=doc.add_paragraph(style=style(doc,sid));pf(p,align,first,before,after,keep,next)
    if text:fmt_run(p.add_run(text),size,cjk,False,False)
    return p
def labeled(doc,label,text,cjk='仿宋_GB2312',sid='49'):
    p=newp(doc,sid=sid,cjk=cjk,keep=False)
    p.paragraph_format.left_indent=Pt(21.2);p.paragraph_format.right_indent=Pt(21.2)
    r=p.add_run(label);fmt_run(r,10,'黑体',bool(label.startswith(('Abstract','keywords'))),False)
    fmt_run(p.add_run(text),10,cjk,False,False)
    return p

def heading(doc,p,level):
    text=''.join(xp(p._p,'.//w:t/text()'))
    for c in list(p._p):
        if c.tag!=qn('w:pPr'):p._p.remove(c)
    p.style=style(doc,'4' if level==1 else '5')
    pf(p,WD_ALIGN_PARAGRAPH.LEFT,0,8 if level==1 else 2,8 if level==1 else 1,True,True)
    match=re.match(r'^(\d+(?:\.\d+)*)\s*(.*)$',text)
    if match:
        fmt_run(p.add_run(match[1]+'  '),12 if level==1 else 10,'黑体',True,False)
        for s in re.split(r'([A-Za-z0-9]+)',match[2]):
            if s:fmt_run(p.add_run(s),12 if level==1 else 10,'黑体',bool(re.fullmatch('[A-Za-z0-9]+',s)),False)
    else:fmt_run(p.add_run(text),10,'黑体',False,False)

def normal_math(n):
    e=deepcopy(n)
    for x in xp(e,'.//w:rPr'):
        if x.getparent() is not None:x.getparent().remove(x)
    for x in xp(e,'.//m:r[not(m:t) and w:br]'):
        x.getparent().remove(x)
    return etree.tostring(e,method='c14n',exclusive=True)

def equation(doc,p,num):
    maths=[deepcopy(m) for m in xp(p._p,'.//m:oMath')]
    for c in list(p._p):
        if c.tag!=qn('w:pPr'):p._p.remove(c)
    p.style=style(doc,'55');pf(p,WD_ALIGN_PARAGRAPH.LEFT,0,2,2,True,False)
    child(p._p.get_or_add_pPr(),'w:overflowPunct',val=0)
    p.paragraph_format.tab_stops.add_tab_stop(Twips(2180),WD_TAB_ALIGNMENT.CENTER)
    p.paragraph_format.tab_stops.add_tab_stop(Twips(4671),WD_TAB_ALIGNMENT.RIGHT)
    fmt_run(p.add_run('\t'),10)
    for m in maths:
        # A trailing empty break is a source layout artifact, not math content.
        for x in xp(m,'.//m:r[not(m:t) and w:br]'):x.getparent().remove(x)
        p._p.append(m)
    # Long array displays use a same-paragraph continuation for the number.
    # This avoids borrowing the adjacent column or reducing the 10 pt math size.
    suffix=('\n\t\t' if num in (8,10) else '\t')+'（'+str(num)+'）'
    fmt_run(p.add_run(suffix),10,italic=False)

def header_text(doc):
    # Reuse retained header paragraphs/borders; replace cached author/title furniture.
    parts={r.target_part.partname.rsplit('/',1)[-1]:r.target_part for r in doc.part.rels.values() if r.reltype.endswith('/header')}
    def rebuild(partname,pieces):
        part=parts[partname];root=part.element
        p=Paragraph(root.find(qn('w:p')),doc)
        # Some retained headers contain a second, stale sample paragraph.
        # Preserve its rule on the active paragraph, then remove sample furniture.
        old_ps=root.findall(qn('w:p'))
        if p._p.get_or_add_pPr().find(qn('w:pBdr')) is None:
            for old_p in old_ps[1:]:
                border=old_p.find(qn('w:pPr')+'/'+qn('w:pBdr'))
                if border is not None:p._p.get_or_add_pPr().append(deepcopy(border));break
        for old_p in old_ps[1:]:root.remove(old_p)
        for c in list(p._p):
            if c.tag!=qn('w:pPr'):p._p.remove(c)
        for text in pieces:
            if text=='PAGE':
                r=p.add_run();f=OxmlElement('w:fldChar');f.set(qn('w:fldCharType'),'begin');r._r.append(f)
                r=p.add_run();f=OxmlElement('w:instrText');f.text=' PAGE ';r._r.append(f)
                r=p.add_run();f=OxmlElement('w:fldChar');f.set(qn('w:fldCharType'),'end');r._r.append(f)
            else:fmt_run(p.add_run(text),9)
        p.paragraph_format.tab_stops.clear_all()
        for pos,al in [(4876,WD_TAB_ALIGNMENT.CENTER),(9752,WD_TAB_ALIGNMENT.RIGHT)]:p.paragraph_format.tab_stops.add_tab_stop(Twips(pos),al)
        p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0)
        border=child(p._p.get_or_add_pPr(),'w:pBdr')
        child(border,'w:bottom',val='single',sz=6,space=3,color='000000')
    rebuild('header1.xml',['第X卷第X期\t','庄云龙  '+TITLE+'\t','PAGE'])
    rebuild('header2.xml',['PAGE','\t电 工 技 术 学 报\tXXXX年X月'])
    first=parts['header3.xml'].element
    for r in xp(first,'.//w:r'):
        fmt_run(__import__('docx.text.run',fromlist=['Run']).Run(r,doc),9)
    for t in xp(first,'.//w:t'):
        if t.text=='电工技术学报':t.text='电 工 技 术 学 报'

def sect(doc,base,cols,start,first=False):
    s=deepcopy(base)
    # Keep the template's first/default/even header relationships.
    for n in ('footerReference','pgNumType'):
        for x in s.findall(qn('w:'+n)):s.remove(x)
    child(s,'w:type',val=start)
    child(s,'w:pgSz',w=11906,h=16840)
    child(s,'w:pgMar',top=1871,bottom=1020,left=1077,right=1077,header=850,footer=500,gutter=0)
    c=child(s,'w:cols',num=cols,space=409,equalWidth=1)
    for x in list(c):c.remove(x)
    title=s.find(qn('w:titlePg'))
    if title is not None:s.remove(title)
    if first:s.append(OxmlElement('w:titlePg'))
    child(s,'w:docGrid',type='lines',linePitch=312)
    return s

def body_format(doc,p,source_style):
    text=''.join(xp(p._p,'.//w:t/text()'))
    has_math=bool(xp(p._p,'.//m:oMath'));has_picture=bool(xp(p._p,'.//w:drawing'))
    p.style=style(doc,'1');pf(p)
    for x in xp(p._p,'.//w:sectPr|.//w:lastRenderedPageBreak|.//w:commentRangeStart|.//w:commentRangeEnd|.//w:commentReference|.//w:footnoteReference'):
        if x.getparent() is not None:x.getparent().remove(x)
    if source_style=='AChapter':heading(doc,p,1);return
    if source_style=='ASub' and not text.startswith('参考文献'):heading(doc,p,2);return
    if text.startswith('参考文献'):
        p.text='参考文献';p.style=style(doc,'58');pf(p,WD_ALIGN_PARAGRAPH.CENTER,0,8,8,True,True)
        p.paragraph_format.page_break_before=True
        for r in p.runs:fmt_run(r,10,'黑体',False,False)
        return
    eq=re.fullmatch(r'\s*\((\d+)\)\s*',text)
    if has_math and eq:equation(doc,p,int(eq.group(1)));return
    if has_picture:
        pf(p,WD_ALIGN_PARAGRAPH.CENTER,0,3,2,True,True)
        for ext in xp(p._p,'.//wp:extent') if False else []:pass
        # Scale uniformly from the actual embedded dimensions, preserving image bytes.
        wpx='{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}extent'
        ax='{http://schemas.openxmlformats.org/drawingml/2006/main}ext'
        for inline in p._p.iter('{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}inline'):
            ex=inline.find(wpx);ow=int(ex.get('cx'));oh=int(ex.get('cy'));nw=int(Cm(7.7));nh=round(oh*nw/ow)
            ex.set('cx',str(nw));ex.set('cy',str(nh))
            for a in inline.iter(ax):a.set('cx',str(nw));a.set('cy',str(nh))
        return
    note=text.startswith('注：')
    caption=source_style in ('ACaption','ATableTitle') and not note
    if source_style=='ARef':
        p.style=style(doc,'59');pf(p,first=-18,keep=False,next=bool(re.match(r'^\[\d+\].*[\u4e00-\u9fff]',text)))
        p.paragraph_format.left_indent=Pt(18)
        # Normalize surnames only inside the author segment, never publisher acronyms.
        head,sep,tail=text.partition('. ')
        if sep:
            head=re.sub(r'\b[A-Z]{2,}\b',lambda m:m.group().capitalize(),head)
            p.text=head+sep+tail
        for r in p.runs:fmt_run(r,9)
        return
    if note:
        pf(p,WD_ALIGN_PARAGRAPH.JUSTIFY,0,0,3,True,False)
        for r in p.runs:fmt_run(r,7.5)
    elif caption:
        is_table=text.startswith(('表','Tab.'))
        pf(p,WD_ALIGN_PARAGRAPH.CENTER,0,1,1,True,True)
        for r in p.runs:fmt_run(r,9,'黑体' if is_table else '宋体',True if text.startswith('Tab.') else False,False)
    else:
        for r in p.runs:fmt_run(r,10)
        if not has_math:
            for br in xp(p._p,'./w:r/w:br[not(@w:type) or @w:type="textWrapping"]'):
                br.getparent().remove(br)
    # Keep the start of an equation with the final lines of its introduction.
    if has_math and not note:p.paragraph_format.keep_with_next=False
    if text.startswith('式中，'):p.paragraph_format.first_line_indent=Pt(0)
    # The old table number in an internal author note is a purely editorial cross-reference.
    for t in xp(p._p,'.//w:t'):
        if t.text and '表7计时' in t.text:t.text=t.text.replace('表7计时','表6计时')
        if t.text and not has_math:t.text=re.sub(r'%\s*/\s*','% / ',t.text)

def format_table(doc,t):
    t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    n=len(t.columns)
    widths={3:[2.45,2.5,2.75],4:[2.2,2.0,2.0,1.5],5:[2.15,1.35,1.4,1.4,1.4]}.get(n,[7.7/n]*n)
    scale=7.95/sum(widths);widths=[w*scale for w in widths]
    for col,w in zip(t.columns,widths):col.width=Cm(w)
    pr=t._tbl.tblPr
    child(pr,'w:tblW',w=round(7.95/2.54*1440),type='dxa')
    mar=child(pr,'w:tblCellMar')
    for side,v in [('top',40),('bottom',40),('left',45),('right',45)]:child(mar,'w:'+side,w=v,type='dxa')
    borders=child(pr,'w:tblBorders')
    for name in ('top','bottom','left','right','insideH','insideV'):child(borders,'w:'+name,val='single' if name in ('top','bottom') else 'nil',sz=8,color='000000')
    for ri,row in enumerate(t.rows):
        trpr=row._tr.get_or_add_trPr();child(trpr,'w:cantSplit')
        if ri==0:child(trpr,'w:tblHeader')
        for ci,c in enumerate(row.cells):
            c.width=Cm(widths[min(ci,len(widths)-1)]);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            tcpr=c._tc.get_or_add_tcPr();child(tcpr,'w:tcW',w=round(widths[min(ci,len(widths)-1)]/2.54*1440),type='dxa')
            bd=child(tcpr,'w:tcBorders')
            for name in ('top','left','right','bottom'):child(bd,'w:'+name,val='single' if ri==0 and name=='bottom' else 'nil',sz=4,color='000000')
            for p in c.paragraphs:
                p.style=style(doc,'1');pf(p,WD_ALIGN_PARAGRAPH.CENTER,0,0,0,False,ri<len(t.rows)-1)
                if ri==0 and not xp(p._p,'.//m:oMath'):
                    text=p.text
                    for e in list(p._p):
                        if e.tag!=qn('w:pPr'):p._p.remove(e)
                    for token in re.split(r'([\u4e00-\u9fff]+)',text):
                        if token:fmt_run(p.add_run(token),9,'黑体',bool(re.search('[A-Za-z0-9]',token)),False)
                    continue
                for r in p.runs:fmt_run(r,9 if ri==0 else 7.5,'黑体' if ri==0 else '宋体',False,False)

def build():
    inv=json.loads((ROOT/'inventory.json').read_text(encoding='utf8'))
    assert sh(SOURCE)==inv['source']['sha256'] and sh(TEMPLATE)==inv['template']['sha256']
    source=Document(SOURCE);doc=Document(TEMPLATE)
    base=deepcopy(doc.sections[0]._sectPr)
    template_body=doc._element.body
    for x in list(template_body):template_body.remove(x)
    # Work from actual template styles, with MD overrides explicit in artifact.md.
    for sid in ('1','49','5','55','52','53'):
        s=style(doc,sid);s.font.size=Pt(10);s.font.name='Times New Roman'
        s.paragraph_format.line_spacing=1
        child(s.element.get_or_add_rPr(),'w:spacing',val=0)
    style(doc,'55').paragraph_format.tab_stops.clear_all()
    doc.core_properties.title=TITLE;doc.core_properties.author='庄云龙';doc.core_properties.subject='电工技术学报模板重排'
    doc.core_properties.comments=''
    p=newp(doc,TITLE,'2',24,'黑体',WD_ALIGN_PARAGRAPH.CENTER,0,15.6,12,True,True)
    p.paragraph_format.left_indent=Pt(40);p.paragraph_format.right_indent=Pt(40)
    newp(doc,'庄云龙','50',14,'楷体_GB2312',WD_ALIGN_PARAGRAPH.CENTER,0,0,3,True,True)
    newp(doc,AFFIL,'48',10,'仿宋_GB2312',WD_ALIGN_PARAGRAPH.CENTER,0,0,6,True,True)
    labeled(doc,'摘要  ',CNAB)
    labeled(doc,'关键词：',KEYS)
    labeled(doc,'中图分类号：','TM614')
    p=newp(doc,ETITLE,'3',14,'宋体',WD_ALIGN_PARAGRAPH.CENTER,0,6,2,True,True)
    for r in p.runs:r.bold=True
    p=newp(doc,'ZHUANG Yunlong','52',10,'宋体',WD_ALIGN_PARAGRAPH.CENTER,0,0,1,True,True)
    for r in p.runs:r.italic=True
    newp(doc,EAFFIL,'53',10,'宋体',WD_ALIGN_PARAGRAPH.CENTER,0,0,6,True,True)
    labeled(doc,'Abstract  ',ENAB,'宋体')
    p=labeled(doc,'keywords：',EKEYS,'宋体');p.paragraph_format.space_after=Pt(7.8)
    p._p.get_or_add_pPr().append(sect(doc,base,1,'continuous',True))
    # Clone actual body and data tables in their order; remap every image relation.
    relmap={}
    for p in source.paragraphs:
        for e in xp(p._p,'.//*[@r:embed]'):
            rid=e.get(qn('r:embed'))
            if rid not in relmap:
                part=source.part.related_parts[rid]
                relmap[rid]=doc.part.get_or_add_image(BytesIO(part.blob))[0]
    start=source.paragraphs[6]._p;end=source.paragraphs[196]._p
    elements=list(source._element.body);content=elements[elements.index(start):elements.index(end)]
    # Treat figures as complete publication blocks and place them after their first call.
    # This lets the intervening comparison text occupy otherwise unused column space.
    for first,last,after in ((132,135,148),(142,145,166)):
        block=[source.paragraphs[i-1]._p for i in range(first,last+1)]
        for e in block:content.remove(e)
        at=content.index(source.paragraphs[after-1]._p)+1
        content[at:at]=block
    old_text=[]
    for e in content:
        if e.tag==qn('w:sectPr'):continue
        el=deepcopy(e)
        for x in xp(el,'.//w:sectPr'):x.getparent().remove(x)
        for x in xp(el,'.//*[@r:embed]'):x.set(qn('r:embed'),relmap[x.get(qn('r:embed'))])
        template_body.append(el)
        if el.tag==qn('w:p'):
            p=Paragraph(el,doc);sp=Paragraph(e,source);body_format(doc,p,sp.style.style_id)
            old_text.append(stream(sp)[0])
        elif el.tag==qn('w:tbl'):format_table(doc,Table(el,doc))
    # Keep mathematical text and tree intact; only the base display size is normalized.
    for rpr in xp(doc._element,'.//m:oMath//w:rPr'):
        size=15 if any(e.tag==qn('w:tc') for e in rpr.iterancestors()) else 20
        child(rpr,'w:sz',val=size);child(rpr,'w:szCs',val=size)
    for n in ('commentRangeStart','commentRangeEnd','commentReference'):
        for x in xp(doc._element,'.//w:'+n):x.getparent().remove(x)
    # Author data supplied by the user; do not add fictitious second authors, grants or dates.
    p=newp(doc,'作者简介','60',7.5,'黑体',WD_ALIGN_PARAGRAPH.LEFT,0,5,2,True,True)
    pb=child(p._p.get_or_add_pPr(),'w:pBdr');child(pb,'w:top',val='single',sz=4,space=3,color='000000')
    p=newp(doc,sid='61',size=7.5,first=0,keep=True,next=True)
    fmt_run(p.add_run('庄云龙  '),7.5,'楷体_GB2312',False,False)
    fmt_run(p.add_run('男，在读硕士研究生，研究方向为电机设计与控制。'),7.5)
    p=newp(doc,'E-mail：xuan1098@126.com','61',7.5,'宋体',WD_ALIGN_PARAGRAPH.LEFT,0,0,0,True,False)
    p._p.get_or_add_pPr().append(sect(doc,base,2,'continuous'))
    p=newp(doc,ETITLE,'3',14,'宋体',WD_ALIGN_PARAGRAPH.CENTER,0,0,4,True,True)
    p.paragraph_format.page_break_before=True
    for r in p.runs:r.bold=True
    p=newp(doc,'ZHUANG Yunlong','52',10,'宋体',WD_ALIGN_PARAGRAPH.CENTER,0,0,2,True,True)
    for r in p.runs:r.italic=True
    newp(doc,EAFFIL,'53',10,'宋体',WD_ALIGN_PARAGRAPH.CENTER,0,0,8,True,True)
    for i,text in enumerate(EXT):
        p=newp(doc,sid='1',first=20,before=0,after=4,keep=False,next=False)
        if i==0:fmt_run(p.add_run('Abstract  '),10,bold=True,italic=False)
        fmt_run(p.add_run(text),10,italic=False)
    p=labeled(doc,'keywords：',EKEYS,'宋体');p.paragraph_format.left_indent=Pt(0);p.paragraph_format.right_indent=Pt(0)
    # A continuous column boundary balances the final reference columns;
    # the title's explicit page break still starts the extended abstract on a new page.
    template_body.append(sect(doc,base,1,'continuous'))
    header_text(doc)
    for section in doc.sections:
        section.footer.is_linked_to_previous=False
        section.footer.paragraphs[0].text=''
    # Unknown received/funding/editor fields are omitted and listed separately.
    settings=doc.settings.element
    child(settings,'w:evenAndOddHeaders')
    child(settings,'w:updateFields',val='true')
    for x in xp(settings,'.//w:noColumnBalance|.//w:doNotBalanceTextColumns'):x.getparent().remove(x)
    for x in xp(doc._element,'.//w:bookmarkStart|.//w:bookmarkEnd'):
        x.getparent().remove(x)
    used_headers={e.get(qn('r:id')) for e in xp(doc._element,'.//w:headerReference')}
    used_images={e.get(qn('r:embed')) for e in xp(doc._element,'.//*[@r:embed]')}
    for rid,rel in list(doc.part.rels.items()):
        if (rel.reltype.endswith('/header') and rid not in used_headers) or (rel.reltype.endswith('/image') and rid not in used_images) or rel.reltype.endswith(('/footnotes','/endnotes','/comments','/commentsExtended','/people','/oleObject')):
            del doc.part.rels[rid]
    # Body citations stay red and superscript in the reordered document.
    reference=False
    for p in doc.paragraphs:
        if p.text=='参考文献':reference=True
        if p.text=='作者简介':reference=False
        if not reference:
            for r in p.runs:
                if re.fullmatch(r'\[\d+(?:[,，-]\d+)*\]',r.text):
                    r.font.color.rgb=RGBColor(255,0,0);r.font.superscript=True;r.italic=False
    # Canonical comparisons ignore permitted font-size changes and empty display breaks.
    a=xp(source._element,'.//m:oMath');b=xp(doc._element,'.//m:oMath')
    assert len(a)==len(b)==247
    assert [normal_math(x) for x in a]==[normal_math(x) for x in b]
    assert [[[''.join(xp(c._tc,'.//w:t/text()')) for c in row.cells] for row in t.rows] for t in source.tables]==[[[''.join(xp(c._tc,'.//w:t/text()')) for c in row.cells] for row in t.rows] for t in doc.tables]
    assert len(doc.inline_shapes)==6
    # Normalize deterministic property order in the new layout.
    orders={
        'pPr':'pStyle keepNext keepLines pageBreakBefore framePr widowControl numPr suppressLineNumbers pBdr shd tabs suppressAutoHyphens kinsoku wordWrap overflowPunct topLinePunct autoSpaceDE autoSpaceDN bidi adjustRightInd snapToGrid spacing ind contextualSpacing mirrorIndents suppressOverlap jc textDirection textAlignment textboxTightWrap outlineLvl divId cnfStyle rPr sectPr pPrChange',
        'sectPr':'headerReference footerReference footnotePr endnotePr type pgSz pgMar paperSrc pgBorders lnNumType pgNumType cols formProt vAlign noEndnote titlePg textDirection bidi rtlGutter docGrid printerSettings sectPrChange',
        'tblPr':'tblStyle tblpPr tblOverlap bidiVisual tblStyleRowBandSize tblStyleColBandSize tblW jc tblCellSpacing tblInd tblBorders shd tblLayout tblCellMar tblLook tblCaption tblDescription tblPrChange',
        'tcPr':'cnfStyle tcW gridSpan hMerge vMerge tcBorders shd noWrap tcMar textDirection tcFitText vAlign hideMark headers cellIns cellDel cellMerge tcPrChange'}
    for root in [doc._element]+[r.target_part.element for r in doc.part.rels.values() if r.reltype.endswith('/header')]:
        for name,order in orders.items():
            ranks={n:i for i,n in enumerate(order.split())}
            for pr in xp(root,'.//w:'+name):
                pr[:]=sorted(list(pr),key=lambda e:ranks.get(etree.QName(e).localname,999))
    doc.save(OUT)
    # Preserve every media payload and verify all referenced equations can be parsed.
    final=Document(OUT)
    image_hash=lambda d:[hashlib.sha256(d.part.related_parts[e.get(qn('r:embed'))].blob).hexdigest() for e in xp(d._element,'.//*[@r:embed]')]
    assert image_hash(source)==image_hash(final)
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None
        for name in z.namelist():
            if name.endswith(('.xml','.rels')):etree.fromstring(z.read(name))
    records={'source':str(SOURCE),'source_sha256':sh(SOURCE),'template':str(TEMPLATE),'template_sha256':sh(TEMPLATE),'rules':str(RULE),'rules_sha256':sh(RULE),'output':str(OUT),'output_sha256':sh(OUT),'OMML':247,'math_semantic_trees_identical':True,'math_changes':'10 pt typography, unwrapped display paragraphs and removal of empty trailing display breaks only','image_payloads_identical':True,'data_table_text_and_grid_structure_preserved':True,'data_tables':len(final.tables),'figures':len(final.inline_shapes),'figure_width_cm':7.7,'CN_abstract_characters':len(CNAB),'EN_short_words':len(ENAB.split()),'EN_extended_words':sum(len(x.split()) for x in EXT),'sections':len(final.sections)}
    (ROOT/'build_verification.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(records,ensure_ascii=False))

if __name__=='__main__':build()
