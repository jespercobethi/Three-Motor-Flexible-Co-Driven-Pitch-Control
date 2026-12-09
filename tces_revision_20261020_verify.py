"""Integrity and template gate checks for this revision (no statistical reruns)."""
from tces_revision_20261020_context import ROOT,SOURCE,TEMPLATE,NS,xp,sh,stream,body_count,TEXT
from tces_revision_20261020_author import OUT,DRAFT,TCOPY,math_elements,CITE_RE
from pathlib import Path,PurePosixPath
from collections import Counter
from copy import deepcopy
import re,json,zipfile,os
from lxml import etree
from docx import Document
from docx.oxml.ns import qn

def wt(e):return ''.join(xp(e,'.//w:t/text()'))
def snapshot_table(t):
 return {'rows':len(t.rows),'cols':len(t.columns),'texts':[[wt(c._tc) for c in row.cells] for row in t.rows],
         'spans':[(x.tag,dict(x.attrib)) for x in xp(t._tbl,'.//w:gridSpan|.//w:vMerge')],
         'math':[''.join(xp(x,'.//m:t/text()')) for x in xp(t._tbl,'.//m:oMath')]}
def refs(d):
 ps=d.paragraphs;first=next(i for i,p in enumerate(ps) if wt(p._p)=='参考文献');last=next(i for i,p in enumerate(ps) if wt(p._p)=='作者简介')
 return [etree.tostring(p._p,method='c14n',exclusive=True) for p in ps[first+1:last]]
def cites(d):
 found=[]
 for p in d.paragraphs:
  t=wt(p._p)
  if t=='参考文献':break
  for run in p.runs:
   if CITE_RE.fullmatch(run.text):
    f=run._r.rPr
    col=f.find(qn('w:color')) if f is not None else None
    va=f.find(qn('w:vertAlign')) if f is not None else None
    rf=f.find(qn('w:rFonts')) if f is not None else None
    found.append({'cite':run.text,'red':col is not None and col.get(qn('w:val')).upper()=='FF0000','super':va is not None and va.get(qn('w:val'))=='superscript','TNR':rf is not None and rf.get(qn('w:ascii'))=='Times New Roman'})
 return found

def main():
 old,doc,td=Document(SOURCE),Document(OUT),Document(TEMPLATE)
 checks=[]
 def ck(id,ok,details):
  checks.append({'id':id,'passed':bool(ok),'details':details});assert ok,(id,details)
 inv=json.loads((ROOT/'input_inventory.json').read_text(encoding='utf8'))
 ck('source_immutable',sh(SOURCE)==inv['source']['sha256'],sh(SOURCE))
 ck('template_immutable_and_copy_exact',sh(TEMPLATE)==inv['template']['sha256']==sh(TCOPY),sh(TEMPLATE))
 ck('247_OMML_identical',math_elements(old)==math_elements(doc) and len(math_elements(doc))==247,247)
 ck('table_count',len(doc.tables)==7,7)
 ck('existing_6_tables_structure_and_values',all(snapshot_table(a)==snapshot_table(b) for a,b in zip(old.tables,doc.tables[:6])),True)
 ck('all_16_references_unchanged',refs(old)==refs(doc),len(refs(doc)))
 oldc,newc=cites(old),cites(doc)
 ck('citation_texts_unchanged',Counter(x['cite'] for x in oldc)==Counter(x['cite'] for x in newc),[x['cite'] for x in newc])
 ck('all_citations_red_TNR_superscript',all(x['red'] and x['TNR'] and x['super'] for x in newc),len(newc))
 shape=[]
 for i,(a,b) in enumerate(zip(old.inline_shapes,doc.inline_shapes),1):
  def img(d,x):return d.part.related_parts[x._inline.graphic.graphicData.pic.blipFill.blip.embed].blob
  same=img(old,a)==img(doc,b)
  if i<=4:ck(f'image{i}_payload_and_size',same and a.width==b.width and a.height==b.height,{'bytes':len(img(doc,b)),'width_cm':b.width/360000,'height_cm':b.height/360000})
  else:ck(f'image{i}_size',abs(b.width/360000-7.7)<1e-6 and abs(b.height/360000-9)<1e-6,{'width_cm':b.width/360000,'height_cm':b.height/360000})
  shape.append({'figure':i,'unchanged':same,'sha256':__import__('hashlib').sha256(img(doc,b)).hexdigest()})
 ck('six_inline_images',len(old.inline_shapes)==len(doc.inline_shapes)==6,6)
 figs=json.loads((ROOT/'figures/data_and_style_verification.json').read_text(encoding='utf8'))
 ck('figure5_6_full_curves_preserved',figs['all21_series_values_exact'] and figs['all_source_hashes_unchanged'] and not figs['smoothing'] and not figs['resampling'],figs['all21_series_values_exact'])
 ck('OMML_OLE_counts',len(xp(doc._element,'.//w:object'))==len(xp(old._element,'.//w:object'))==0,{'OMML':247,'OLE':0})
 template_geometry={name:etree.tostring(td.sections[0]._sectPr.find(qn('w:'+name)),method='c14n',exclusive=True) for name in ('pgSz','pgMar','docGrid')}
 for i,s in enumerate(doc.sections,1):
  ck(f'section{i}_template_geometry',all(etree.tostring(s._sectPr.find(qn('w:'+name)),method='c14n',exclusive=True)==v for name,v in template_geometry.items()),{name:dict(s._sectPr.find(qn('w:'+name)).attrib) for name in template_geometry})
 cols=[s._sectPr.find(qn('w:cols')).get(qn('w:num'),'1') for s in doc.sections]
 ck('logical_columns_1_2_1',cols==['1','2','1'],cols)
 ck('single_column_table7_width',doc.tables[6]._tbl.tblPr.find(qn('w:tblW')).get(qn('w:w'))=='4365','4365 dxa')
 for i,t in enumerate(doc.tables,1):
  for row,edge,pt in [(0,'top','8'),(0,'bottom','4'),(len(t.rows)-1,'bottom','8')]:
   ck(f'table{i}_{row}_{edge}',all(c._tc.tcPr.find(qn('w:tcBorders')).find(qn('w:'+edge)).get(qn('w:val'))=='single' for c in t.rows[row].cells),'explicit cell border')
 # Geometry projection against the shipped gate's declared types, not full OOXML.
 gate=ROOT/'work/template_geometry_gate.xsd'
 schema_uri=Path('C:/Users/xuan1/.codex/skills/minimax-docx/assets/xsd/business-rules.xsd').as_uri()
 gate.write_text(f'''<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:w="{NS['w']}" targetNamespace="{NS['w']}" elementFormDefault="qualified"><xs:include schemaLocation="{schema_uri}"/><xs:element name="gate" type="w:CT_GateCheckSectPr"/></xs:schema>''',encoding='utf8')
 schema=etree.XMLSchema(etree.parse(str(gate)))
 for s in doc.sections:
  e=etree.Element(qn('w:gate'),nsmap={'w':NS['w']})
  for name in ('pgSz','pgMar'):
   x=deepcopy(s._sectPr.find(qn('w:'+name)))
   # The skill's type schema declares unqualified attributes. Project values
   # explicitly; actual WordprocessingML retains all namespace-qualified attrs.
   for key,val in list(x.attrib.items()):del x.attrib[key];x.set(etree.QName(key).localname,val)
   e.append(x)
  schema.assertValid(e)
 ck('business_rules_XSD_geometry_projection',True,'3 sections passed; full ECMA-376 schema and unavailable .NET CLI are not claimed')
 # Whole-package XML parse and internal part-target checks.
 badrels=[]
 with zipfile.ZipFile(OUT) as z:
  names=set(z.namelist());parsed={n:etree.fromstring(z.read(n)) for n in names if n.endswith(('.xml','.rels'))}
  for n,e in parsed.items():
   if not n.endswith('.rels'):continue
   base=PurePosixPath('') if n=='_rels/.rels' else PurePosixPath(n).parent.parent
   for r in e:
    if r.get('TargetMode')=='External':continue
    target=os.path.normpath(str(base/r.get('Target'))).replace('\\','/').lstrip('/')
    if target not in names:badrels.append([n,r.get('Id'),target])
  ck('all_package_XML_and_internal_targets',not badrels,badrels)
  used={n.get(qn('w:val')) for n in xp(doc._element,'.//w:pStyle|.//w:rStyle|.//w:tblStyle')}
  defined={n.get(qn('w:styleId')) for n in parsed['word/styles.xml']}
  ck('all_used_styles_defined',not (used-defined),sorted(used))
  b=doc._element.body
  ck('body_final_sectPr_last',b[-1].tag==qn('w:sectPr'),True)
  for tag,pr in [('p','pPr'),('r','rPr'),('tbl','tblPr'),('tr','trPr'),('tc','tcPr')]:
   ck('property_first_'+tag,all(not any(c.tag==qn('w:'+pr) for c in e) or e[0].tag==qn('w:'+pr) for e in xp(doc._element,'.//w:'+tag)),True)
 text='\n'.join(wt(p._p) for p in doc.paragraphs)
 pending=re.findall('【[^】]*】',text)
 ck('only_two_M3_author_markers',pending==['【需作者核对原文】']*2,pending)
 ck('no_E1_E4_process_placeholders',not re.search(r'【待作者补充|结合E[1-4]|E[1-4][，、：]',text),True)
 ck('no_freeze_or_finite_pair_term',all(x not in text for x in ('冻结参数','有限配对','reported capability proportions','Firstly','Secondly','Thirdly')),True)
 ck('main_body_Han_target',body_count(doc)<=5600,{'before':body_count(old),'after':body_count(doc),'scope':'引言至结论，含标题；不含公式、表格、图表题注、摘要、参考文献及核对标记'})
 # Check Latin/digits in every ordinary run, excluding the protected Math objects.
 wrongfonts=[]
 for i,p in enumerate(doc.paragraphs,1):
  for r in p.runs:
   if re.search('[A-Za-z0-9]',r.text):
    rf=r._r.rPr.rFonts if r._r.rPr is not None else None
    if rf is None or rf.get(qn('w:ascii'))!='Times New Roman' or rf.get(qn('w:hAnsi'))!='Times New Roman':wrongfonts.append([i,r.text])
 for ti,t in enumerate(doc.tables,1):
  for row in t.rows:
   for c in row.cells:
    for p in c.paragraphs:
     for r in p.runs:
      if re.search('[A-Za-z0-9]',r.text):
       rf=r._r.rPr.rFonts if r._r.rPr is not None else None
       if rf is None or rf.get(qn('w:ascii'))!='Times New Roman':wrongfonts.append(['table'+str(ti),r.text])
 ck('ordinary_Latin_numbers_TNR',not wrongfonts,wrongfonts)
 badhead=[]
 for i,p in enumerate(doc.paragraphs,1):
  if p.style.style_id=='5':
   for r in p.runs:
    if re.search('[\u4e00-\u9fff]',r.text):
     rf=r._r.rPr.rFonts if r._r.rPr is not None else None
     if r.bold is not False or rf is None or rf.get(qn('w:eastAsia'))!='黑体':badhead.append([i,r.text])
 ck('subheading_CJK_Heiti_not_bold',not badhead,badhead)
 allmath='\n'.join(''.join(xp(m,'.//m:t/text()')) for m in xp(doc._element,'.//m:oMath'))
 report={'result':'PASS','output':str(OUT),'output_sha256':sh(OUT),'checks':checks,'images':shape,'new_simulations':0,'new_bootstraps':0,'OMML_canonical_identical_count':247,'body_Han_before':body_count(old),'body_Han_after':body_count(doc),'citation_count':len(newc),'scope_note':'Not a new mock peer review; no full statistical reproducibility claim.'}
 (ROOT/'完整性与模板检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'result':'PASS','checks':len(checks),'body_Han':body_count(doc),'red_citations':len(newc),'math_objects':247},ensure_ascii=False))

if __name__=='__main__':main()
