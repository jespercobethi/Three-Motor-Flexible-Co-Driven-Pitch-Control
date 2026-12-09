"""Precise closed-loop prose edits. No model/statistical analysis is executed."""
from tces_closedloop_20261020_context import ROOT,SOURCE,OUT,GUIDE,TEXT,NS,xp,stream,text,sh,can
from tces_closedloop_20261020_text import EDITS,LOCAL,RULES,ANGLE_CN,ANGLE_EN
from tces_restore_20261020 import rewrite,replace_text_nodes,flat_citations,CITE
from pathlib import Path,PurePosixPath
from copy import deepcopy
from collections import Counter
import json,re,shutil,zipfile,sys,os
from lxml import etree
from docx import Document
from docx.oxml.ns import qn
from docx.shared import RGBColor
sys.stdout.reconfigure(encoding='utf8')

def visible(d):
 return '\n'.join(''.join(xp(e,'.//w:t/text()')) for e in d._element.body)
def char_count(s):return len(re.sub(r'\s+','',s))
def han(s):return len(re.findall('[\u4e00-\u9fff]',s))
def section(d,start,end):
 on=False;ss=[]
 for e in d._element.body:
  s=''.join(xp(e,'.//w:t/text()'))
  if s.startswith(start):on=True
  elif on and s.startswith(end):break
  if on:ss.append(s)
 return '\n'.join(ss)

def build():
 inv=json.loads((ROOT/'input_inventory.json').read_text(encoding='utf8'))
 assert sh(SOURCE)==inv['sha256'] and not inv['numbered_text_mismatches']
 d=Document(SOURCE);orig={i:p for i,p in enumerate(d.paragraphs,1)}
 edits=dict(EDITS)
 edits[4]=stream(orig[4]).replace('两组对比中系统的桨距角跟踪误差保持在相近量级，配对差置信区间均跨零。',ANGLE_CN)
 edits[10]=stream(orig[10]).replace('Pitch-angle tracking errors remain on a similar scale in both comparisons, with the paired-difference confidence intervals crossing zero.',ANGLE_EN)
 for i,changes in LOCAL.items():
  s=edits.get(i,stream(orig[i]))
  for old,new in changes:
   assert old in s,(i,old);s=s.replace(old,new)
  edits[i]=s
 log=[]
 for i,new in sorted(edits.items()):
  old=stream(orig[i]);assert old!=new
  if i==4:replace_text_nodes(orig[i],'两组对比中系统的桨距角跟踪误差保持在相近量级，配对差置信区间均跨零。',ANGLE_CN)
  elif i==10:replace_text_nodes(orig[i],'Pitch-angle tracking errors remain on a similar scale in both comparisons, with the paired-difference confidence intervals crossing zero.',ANGLE_EN)
  else:rewrite(orig[i],new)
  log.append({'P':i,'before':old,'after':new,'items':RULES.get(i,'C3')})
 def move_after(anchor,ids):
  for i in ids:
   e=orig[i]._p;e.getparent().remove(e);anchor.addnext(e);anchor=e
 move_after(orig[122]._p,range(129,133))
 move_after(orig[145]._p,range(148,152))
 # Keep the two short response-analysis paragraphs together. This fills the
 # next column while respecting B2: figure 6 must precede subsection 4.3.
 orig[139].paragraph_format.keep_together=True
 orig[139].paragraph_format.keep_with_next=True
 orig[140].paragraph_format.keep_together=True
 # The ordered original OMML payloads must all be identical, including the ℱ.
 assert [can(x) for x in xp(d._element,'.//m:oMath')]==[can(x) for x in xp(Document(SOURCE)._element,'.//m:oMath')]
 outinputs=ROOT/'inputs';outinputs.mkdir(exist_ok=True)
 for p in (SOURCE,GUIDE,TEXT):shutil.copy2(p,outinputs/p.name)
 d.core_properties.subject='正文恢复稿闭环文字修正'
 d.save(OUT)
 (ROOT/'changes.json').write_text(json.dumps(log,ensure_ascii=False,indent=2),encoding='utf8')
 return d

def verify(d):
 old=Document(SOURCE);checks=[]
 def check(name,ok,detail=None):
  checks.append({'check':name,'passed':bool(ok),'details':detail});assert ok,(name,detail)
 check('source_immutable',sh(SOURCE)==json.loads((ROOT/'input_inventory.json').read_text(encoding='utf8'))['sha256'])
 ma=[can(x) for x in xp(old._element,'.//m:oMath')];mb=[can(x) for x in xp(d._element,'.//m:oMath')]
 check('all_247_OMML_identical',ma==mb and len(mb)==247,247)
 check('all_6_tables_XML_identical',len(d.tables)==6 and all(can(a._tbl)==can(b._tbl) for a,b in zip(old.tables,d.tables)))
 check('all_6_images_XML_identical',len(d.inline_shapes)==6 and all(can(a._inline)==can(b._inline) for a,b in zip(old.inline_shapes,d.inline_shapes)))
 check('all_image_bytes_identical',all(old.part.related_parts[a._inline.graphic.graphicData.pic.blipFill.blip.embed].blob==d.part.related_parts[b._inline.graphic.graphicData.pic.blipFill.blip.embed].blob for a,b in zip(old.inline_shapes,d.inline_shapes)))
 check('styles_XML_identical',can(old.styles.element)==can(d.styles.element))
 for n in (4,10):
  a=old.paragraphs[n-1];b=d.paragraphs[n-1]
  check('abstract_label_body_font_split_'+str(n),a.runs[0].text==b.runs[0].text and len(b.runs[-1].text)>100 and can(a.runs[-1]._r.rPr)==can(b.runs[-1]._r.rPr))
 check('section_properties_identical',[can(s._sectPr) for s in old.sections]==[can(s._sectPr) for s in d.sections])
 check('reference_identities_unchanged',flat_citations(old)==flat_citations(d))
 calls=[];font_bad=[];bodyrows=[]
 for i,p in enumerate(d.paragraphs,1):
  bodyrows.append({'Pnew':i,'text':text(p)})
  for r in p.runs:
   if re.search('[A-Za-z0-9]',r.text):
    rf=r._r.rPr.rFonts if r._r.rPr is not None else None
    if rf is None or rf.get(qn('w:ascii'))!='Times New Roman' or rf.get(qn('w:hAnsi'))!='Times New Roman':font_bad.append([i,r.text])
  if text(p)=='参考文献':break
  for r in p.runs:
   if CITE.fullmatch(r.text):calls.append({'text':r.text,'red':r.font.color.rgb==RGBColor(255,0,0),'super':r.font.superscript is True})
 check('all_23_citations_red_superscript',len(calls)==23 and all(x['red'] and x['super'] for x in calls),calls)
 check('Latin_and_digits_TNR',not font_bad,font_bad)
 full=visible(d)
 check('only_front_English_info',sum(text(p).startswith('Abstract') for p in d.paragraphs)==1 and sum(text(p).startswith('Simulation Study') for p in d.paragraphs)==1)
 check('no_table7_no_author_markers',all(x not in full for x in ('表7','Tab.7','【需作者','【待作者')))
 badwords=['消融','反算记忆','同源','容量比例','极易','颗粒度','保持桨距跟踪精度','有效性','较低的在线计算开销','冻结','有限配对','力矩','份额','回算','迟报','证实','显著','优于']
 hits=[w for w in badwords if w in full]
 check('locked_terminology',not hits and not re.search('(?<!角)动量',full),hits)
 ps=d.paragraphs;ix=lambda prefix:next(i for i,p in enumerate(ps) if text(p).startswith(prefix))
 check('figure3_before_table3',ix('图3 ')<ix('表3 '))
 check('figure6_before_4_3',ix('图6 ')<ix('4.3 '))
 check('figure5_panel_identities',all(t in full for t in ('（a）动态分配支路转矩','（b）同外环静态分配支路转矩','（c）瞬时比例偏差RMS')))
 check('figure5_RMS_method_mapping','动态1 652.410 N·m、静态2 217.237 N·m' in full)
 oldf=visible(old);counts={'visible_characters':{'before':char_count(oldf),'after':char_count(full)},'Han_characters':{'before':han(oldf),'after':han(full)}}
 for v in counts.values():v['editorial_change_percent']=100*(v['after']-v['before'])/v['before']
 check('within_3_percent',all(abs(v['editorial_change_percent'])<=3 for v in counts.values()),counts)
 section_counts={}
 for key,nxt in [('3.2 ','3.3 '),('3.3 ','4  '),('4.1 ','4.2 ')]:
  a=section(old,key,nxt);b=section(d,key,nxt)
  val={'before':char_count(a),'after':char_count(b),'Han_before':han(a),'Han_after':han(b)};section_counts[key]=val
  check('same_section_not_expanded_'+key,char_count(b)<=char_count(a) and han(b)<=han(a),val)
 # The complete original reference list and author bio are untouched.
 def refs(doc):
  pp=doc.paragraphs;i=next(i for i,p in enumerate(pp) if text(p)=='参考文献');return [can(p._p) for p in pp[i:]]
 check('references_and_author_bio_unchanged',refs(old)==refs(d))
 # Parse all ZIP XML, and check internal part relationships.
 badrel=[]
 with zipfile.ZipFile(OUT) as z:
  names=set(z.namelist())
  for name in names:
   if not name.endswith(('.xml','.rels')):continue
   e=etree.fromstring(z.read(name))
   if name.endswith('.rels'):
    base=PurePosixPath('') if name=='_rels/.rels' else PurePosixPath(name).parent.parent
    for r in e:
     if r.get('TargetMode')=='External':continue
     path=os.path.normpath(str(base/r.get('Target'))).replace('\\','/').lstrip('/')
     if path not in names:badrel.append([name,path])
 check('all_XML_parts_and_relationships',not badrel,badrel)
 # Numerical coverage uses the supplied check's lexical grammar. No new stats.
 def numset(s):return {t.replace(' ','') for t in re.findall(r'\d+(?:\s\d{3})*(?:\.\d+)?',s)}
 adds=sorted(numset(full)-numset(oldf));loss=sorted(numset(oldf)-numset(full))
 allowed={'0.605079','1.098851','1.099494','1164.525','380.208','434.867','328.320','92'}
 check('new_numbers_have_M2_M9_or_A8_source',not(set(adds)-allowed),adds)
 # 356.750 remains elsewhere; all table numbers stay exact by XML equality.
 check('no_existing_number_token_lost',not loss,loss)
 data={'result':'PASS','source_sha256':sh(SOURCE),'output_sha256':sh(OUT),'checks':checks,'counts':counts,'section_counts':section_counts,'new_number_tokens':adds,'lost_number_tokens':loss,'OMML_count':247,'citations':23,'new_simulations':0,'new_bootstraps':0,'new_scientific_percentages_or_pair_differences':0}
 (ROOT/'integrity_checks.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 # For the author's check script: prose text includes all tables, not equation linearizations.
 (ROOT/'原稿可见文字.txt').write_text(oldf,encoding='utf8');(ROOT/'修改稿可见文字.txt').write_text(full,encoding='utf8')
 (ROOT/'修改稿编号文本.txt').write_text('\n'.join(f'[P{i:03}] {stream(p)}' for i,p in enumerate(d.paragraphs,1)),encoding='utf8')
 print(json.dumps({'result':'PASS','output':str(OUT),'math':247,'tables':6,'images':6,'citations':23,'counts':counts,'new_number_tokens':adds},ensure_ascii=False))

if __name__=='__main__':verify(build())
