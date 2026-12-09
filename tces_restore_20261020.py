"""Restore author-supplied prose and clean duplicate material in a COPY.

python-docx preserves the package. OMML is retained in place as XML elements.
Only seven explicitly requested feasible-set F characters may change to U+2131.
"""
from pathlib import Path
from copy import deepcopy
from collections import Counter
import json,re,hashlib,shutil,zipfile,sys
from lxml import etree
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.shared import Pt,RGBColor
from tces_restore_20261020_text import INTRO,EDITS,KEYWORDS,ABSTRACT_OLD,ABSTRACT_NEW,PEAK_OLD,PEAK_NEW,RECON_NEW
sys.stdout.reconfigure(encoding='utf8')

BASE=Path('D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版')
SOURCE=BASE/'依据修改意见精修与模板副本_20261020/三电机共驱叶片变桨协调控制仿真研究_电工技术学报_修订套版稿_20261020.docx'
ROOT=BASE/'正文恢复与重复内容清理_20261020'
OUT=ROOT/'三电机共驱叶片变桨协调控制仿真研究_电工技术学报_正文恢复与清理修正稿_20261020.docx'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def xp(n,p):return etree.XPath(p,namespaces=NS)(n)
def sh(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def can(n):return etree.tostring(n,method='c14n',exclusive=True)
def text(p):return ''.join(xp(p._p,'.//w:t/text()'))
def stream(p):
 s='';n=0
 for c in p._p:
  if c.tag in (qn('m:oMath'),qn('m:oMathPara')):s+=f'⟪M{n}⟫';n+=1
  elif c.tag!=qn('w:pPr'):s+=''.join(xp(c,'.//w:t/text()'))
 return s
MATH=re.compile(r'⟪M(\d+)⟫')
CITE=re.compile(r'\[(?:[1-9]|1[0-6])(?:[,，](?:[1-9]|1[0-6]))*\]')
CHANGES=[]

def fmt(r,base=None,bold=None):
 if base is not None:
  old=r._r.rPr
  if old is not None:r._r.remove(old)
  r._r.insert(0,deepcopy(base))
 if bold is not None:r.bold=bold
 return r

def ordinary_pr(p):
 for r in p.runs:
  if r.text and not CITE.fullmatch(r.text):return deepcopy(r._r.rPr)
 return None

def write_text(p,s,pr):
 for part in re.split('('+CITE.pattern+')',s):
  if not part:continue
  r=fmt(p.add_run(part),pr)
  if CITE.fullmatch(part):r.font.color.rgb=RGBColor(255,0,0);r.font.superscript=True

def rewrite(p,new):
 assert not xp(p._p,'.//w:drawing|.//w:object')
 maths=[deepcopy(c) for c in p._p if c.tag in (qn('m:oMath'),qn('m:oMathPara'))]
 assert [int(x) for x in MATH.findall(new)]==list(range(len(maths))),('math mismatch',new)
 pr=ordinary_pr(p);before=[can(m) for m in xp(p._p,'.//m:oMath')]
 for c in list(p._p):
  if c.tag!=qn('w:pPr'):p._p.remove(c)
 start=0
 for m in MATH.finditer(new):
  write_text(p,new[start:m.start()],pr);p._p.append(maths[int(m.group(1))]);start=m.end()
 write_text(p,new[start:],pr)
 assert [can(m) for m in xp(p._p,'.//m:oMath')]==before

def replace_text_nodes(p,old,new):
 ts=xp(p._p,'.//w:t');s=''.join(t.text or '' for t in ts)
 assert old in s,(old,s)
 a=s.index(old);b=a+len(old);pos=0;done=False
 for t in ts:
  v=t.text or '';lo=pos;hi=pos+len(v);pos=hi
  if hi<=a or lo>=b:continue
  if not done:t.text=v[:a-lo]+new+(v[b-lo:] if b<=hi else '');done=True
  else:t.text=v[max(0,b-lo):] if hi>=b else ''
 assert ''.join(t.text or '' for t in ts)==s.replace(old,new,1)

def flat_citations(doc):
 out=[]
 for p in doc.paragraphs:
  if text(p)=='参考文献':break
  for m in CITE.finditer(text(p)):out.extend(re.findall(r'\d+',m.group()))
 return Counter(out)

def do_edit():
 ROOT.mkdir(exist_ok=True);beforehash=sh(SOURCE)
 inv=json.loads((ROOT/'before_inventory.json').read_text(encoding='utf8'))
 assert inv['sha256']==beforehash
 d=Document(SOURCE);orig={i:p for i,p in enumerate(d.paragraphs,1)}
 # Delete process markers only, retaining their paragraphs and formatted citations.
 removed=0
 for i,p in orig.items():
  while '【需作者核对原文】' in text(p):
   replace_text_nodes(p,'【需作者核对原文】','');removed+=1
 assert removed==2
 # Replace the four old intro paragraphs with the supplied five paragraphs.
 for i,s in zip(range(13,17),INTRO[:4]):rewrite(orig[i],s)
 e=deepcopy(orig[16]._p);orig[16]._p.addnext(e);newintro=Paragraph(e,orig[16]._parent);rewrite(newintro,INTRO[4])
 CHANGES.append({'anchor':'0 引言','action':'四段压缩文本改为作者提供的五段完整引言；文献编号不变，标引全部保持红色上标。'})
 # Precise text-node edits retain the existing abstract label and font split.
 replace_text_nodes(orig[4],ABSTRACT_OLD,ABSTRACT_NEW)
 # Match the English short abstract to the revised statistical wording.
 replace_text_nodes(orig[10],
  'The angle-tracking difference intervals cross zero in both comparisons, so an additional tracking advantage is not established.',
  'Pitch-angle tracking errors remain on a similar scale in both comparisons, with the paired-difference confidence intervals crossing zero.')
 keyword_runs=[deepcopy(r._r.rPr) for r in orig[11].runs]
 for c in list(orig[11]._p):
  if c.tag!=qn('w:pPr'):orig[11]._p.remove(c)
 label='Key words：'
 fmt(orig[11].add_run(label),keyword_runs[0],True)
 fmt(orig[11].add_run(KEYWORDS[len(label):]),keyword_runs[-1],False)
 for i,s in EDITS.items():
  before=stream(orig[i]);rewrite(orig[i],s)
  CHANGES.append({'source_paragraph':i,'before':before,'after':s})
 # Keep figure 2 at its first call. Its complete block fits before the long
 # local-current-loop paragraph, avoiding a largely empty preceding column.
 anchor=orig[36]._p
 for i in range(38,42):
  block=orig[i]._p;block.getparent().remove(block);anchor.addnext(block);anchor=block
 CHANGES.append({'action':'图2整组提前至1.3节首次引用后、本地电流环说明前；不改图片尺寸、题注或段落样式，减少整组移栏形成的留白。'})
 anchor=orig[133]._p
 for i in range(135,139):
  block=orig[i]._p;block.getparent().remove(block);anchor.addnext(block);anchor=block
 CHANGES.append({'action':'图4紧随4.2节首次引用，后续响应分析接图后；保留图片与题注整组以填补栏底空间。'})
 # Figure 6 stays in the next column as a complete publication block. Let the
 # short adjacent subsection introduction use the preceding column's remainder.
 anchor=orig[144]._p
 for i in (149,150):
  block=orig[i]._p;block.getparent().remove(block);anchor.addnext(block);anchor=block
 CHANGES.append({'action':'4.3节短引段前排以填充图6整体换栏留下的空间；图6位于紧邻下一栏，原图与题注均不拆分。'})
 anchor=orig[153]._p
 for block in (orig[155]._p,orig[156]._p,d.tables[4]._tbl,orig[157]._p):
  block.getparent().remove(block);anchor.addnext(block);anchor=block
 CHANGES.append({'action':'表4和表5连续排布，相关结果分析接两表之后；表格与题注结构、样式及内容均不变。'})
 replace_text_nodes(orig[122],PEAK_OLD,PEAK_NEW)
 recon=[p for p in orig.values() if text(p).startswith('动态转矩重构RMS均值')]
 assert len(recon)==1;rewrite(recon[0],RECON_NEW)
 replace_text_nodes(orig[166],'计时批次与硬件配置尚待核对。','')
 # Remove the now-unwanted final table/caption/note block only.
 assert len(d.tables)==7 and text(orig[167]).startswith('表7') and text(orig[168]).startswith('Tab.7')
 t7=d.tables[-1]._tbl
 t7.getparent().remove(t7)
 for i in (167,168,169,178):orig[i]._p.getparent().remove(orig[i]._p)
 CHANGES.append({'action':'删除表7、中英文题注及表注；保留表1—6。删除5.2开头的心算估算段，5.2现为两段。'})
 # Delete the trailing English block by author-bio anchor, not unreliable indices.
 assert text(orig[213]).startswith('E-mail') and text(orig[214]).startswith('Simulation Study')
 assert all(not xp(orig[i]._p,'.//m:oMath|.//w:drawing|.//w:object') for i in range(214,222))
 for i in range(214,222):orig[i]._p.getparent().remove(orig[i]._p)
 # Retain the original two-column end boundary to balance the reference page.
 # The final (now empty) section uses the same two-column layout, never cols=1.
 end2=deepcopy(orig[213]._p.pPr.find(qn('w:sectPr')))
 assert end2 is not None and end2.find(qn('w:cols')).get(qn('w:num'))=='2'
 oldfinal=d._element.body.find(qn('w:sectPr'));d._element.body.remove(oldfinal);d._element.body.append(deepcopy(end2))
 CHANGES.append({'action':'删除作者简介之后全部8段英文信息；文首英文信息保留。末节改为与正文相同的双栏空终止节，沿用原节边界以平衡末页。'})
 # The reference heading already starts on a new page. A same-layout
 # continuous boundary balances the last main-text page without new padding.
 assert orig[184]._p.pPr.find(qn('w:sectPr')) is None
 orig[184]._p.pPr.append(deepcopy(end2))
 CHANGES.append({'action':'在结论末尾增加相同双栏参数的连续边界，平衡正文结束页；不改页面几何或正文栏宽，不新增空白段落。'})
 # Change only feasible-set glyphs. Friction F in (17) is intentionally untouched.
 glyph_changes=[]
 for i in (56,78,79,81):
  for n in xp(orig[i]._p,'.//m:t'):
   if n.text and 'F' in n.text:
    old=n.text;n.text=old.replace('F','ℱ');glyph_changes.append({'source_paragraph':i,'before':old,'after':n.text})
 assert len(glyph_changes)==7,glyph_changes
 assert 'F' in ''.join(xp(orig[87]._p,'.//m:t/text()')) and 'ℱ' not in ''.join(xp(orig[87]._p,'.//m:t/text()'))
 d.core_properties.subject='正文恢复、重复内容清理及可行集符号修正'
 # All originals remain immutable; output is a separately named copy.
 shutil.copy2(SOURCE,ROOT/'输入稿_只读备份.docx')
 d.save(OUT)
 assert sh(SOURCE)==beforehash
 (ROOT/'文本与结构变更记录.json').write_text(json.dumps({'source_sha256':beforehash,'output_sha256':sh(OUT),'markers_removed':removed,'removed_tail_source_paragraphs':list(range(214,222)),'math_glyph_changes':glyph_changes,'changes':CHANGES},ensure_ascii=False,indent=2),encoding='utf8')
 return d

def verify(d):
 old=Document(SOURCE);fresh=Document(OUT);results=[]
 def check(name,ok,details=None):
  results.append({'check':name,'passed':bool(ok),'details':details});assert ok,(name,details)
 a=xp(old._element,'.//m:oMath');b=xp(fresh._element,'.//m:oMath')
 check('native_math_object_count',len(a)==len(b)==247,len(b))
 changed=[]
 for i,(x,y) in enumerate(zip(a,b),1):
  if can(x)==can(y):continue
  rev=deepcopy(y)
  for t in xp(rev,'.//m:t'):
   if t.text:t.text=t.text.replace('ℱ','F')
  check('math_difference_only_U2131_'+str(i),can(x)==can(rev))
  changed.append(i)
 check('five_math_objects_seven_glyphs_only',len(changed)==5 and sum(t.text.count('ℱ') for t in xp(fresh._element,'.//m:t') if t.text)==7,changed)
 check('first_six_tables_XML_exact',len(fresh.tables)==6 and all(can(x._tbl)==can(y._tbl) for x,y in zip(old.tables,fresh.tables)),6)
 check('all_six_images_XML_exact',len(fresh.inline_shapes)==6 and all(can(x._inline)==can(y._inline) for x,y in zip(old.inline_shapes,fresh.inline_shapes)),6)
 check('all_six_image_payloads_exact',all(old.part.related_parts[x._inline.graphic.graphicData.pic.blipFill.blip.embed].blob==fresh.part.related_parts[y._inline.graphic.graphicData.pic.blipFill.blip.embed].blob for x,y in zip(old.inline_shapes,fresh.inline_shapes)))
 check('styles_part_unchanged',can(old.styles.element)==can(fresh.styles.element))
 check('flattened_reference_identity_counts',flat_citations(old)==flat_citations(fresh),dict(flat_citations(fresh)))
 calls=[];badfonts=[]
 for i,p in enumerate(fresh.paragraphs,1):
  for r in p.runs:
   if re.search('[A-Za-z0-9]',r.text):
    rf=r._r.rPr.rFonts if r._r.rPr is not None else None
    if rf is None or rf.get(qn('w:ascii'))!='Times New Roman':badfonts.append([i,r.text])
   if CITE.fullmatch(r.text) and i<next(j for j,v in enumerate(fresh.paragraphs,1) if text(v)=='参考文献'):
    calls.append(r.text)
    check('red_superscript_'+str(i)+'_'+r.text,r.font.color.rgb==RGBColor(255,0,0) and r.font.superscript is True)
 check('TNR_fonts_in_ordinary_Latin',not badfonts,badfonts)
 alltxt='\n'.join(text(p) for p in fresh.paragraphs)
 check('no_process_marker_or_table7',all(x not in alltxt for x in ('【需作者核对原文】','计时批次与硬件配置尚待核对','表7','Tab.7')),True)
 check('one_English_title_Abstract_keyword_set',sum(text(p).startswith('Simulation Study') for p in fresh.paragraphs)==1 and sum(text(p).startswith('Abstract') for p in fresh.paragraphs)==1 and alltxt.count('Key words：')==1)
 intro_i=next(i for i,p in enumerate(fresh.paragraphs) if text(p).startswith('0  引言'))
 chap1_i=next(i for i,p in enumerate(fresh.paragraphs) if text(p).startswith('1  三电机'))
 check('exactly_five_intro_paragraphs',chap1_i-intro_i-1==5)
 sec52=next(i for i,p in enumerate(fresh.paragraphs) if text(p).startswith('5.2 '));sec6=next(i for i,p in enumerate(fresh.paragraphs) if text(p).startswith('6  结论'))
 check('exactly_two_5_2_paragraphs',sec6-sec52-1==2)
 check('columns_preserved_without_single_column_tail',[s._sectPr.find(qn('w:cols')).get(qn('w:num'),'1') for s in fresh.sections]==['1','2','2','2'])
 same_geometry=True
 for i,s in enumerate(fresh.sections):
  for name in ('pgMar','pgSz'):
   if can(s._sectPr.find(qn('w:'+name)))!=can(old.sections[min(i,1)]._sectPr.find(qn('w:'+name))):same_geometry=False
 check('geometry_preserved',same_geometry)
 check('reference_list_and_bio_unchanged',all(can(x._p)==can(y._p) for x,y in zip(old.paragraphs[184:213],fresh.paragraphs[-29:])),None)
 (ROOT/'完整性检查.json').write_text(json.dumps({'result':'PASS','checks':results,'red_callouts':len(calls),'math_count':247,'math_object_glyph_changes':changed,'tables':6,'figures':6,'source_sha256':sh(SOURCE),'output_sha256':sh(OUT)},ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'result':'PASS','output':str(OUT),'math':247,'math_objects_changed_only_for_F':changed,'tables':6,'figures':6,'red_callouts':len(calls),'paragraphs':len(fresh.paragraphs)},ensure_ascii=False))

if __name__=='__main__':verify(do_edit())
