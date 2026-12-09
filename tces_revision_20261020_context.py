from pathlib import Path
import hashlib,json,re,sys,zipfile,csv,statistics,shutil
from lxml import etree
from docx import Document
sys.stdout.reconfigure(encoding='utf8')
BASE=Path('D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版')
PRIOR=BASE/'按新模板编排与审阅_20261020'
ROOT=BASE/'依据修改意见精修与模板副本_20261020'
ROOT.mkdir(exist_ok=True)
SOURCE=PRIOR/'三电机共驱叶片变桨协调控制仿真研究_电工技术学报_模板重排稿_20261020.docx'
TEMPLATE=Path('D:/Three motors journal/paper/电工技术学报/《电工技术学报》论文模板.docx')
GUIDE=Path('C:/Users/xuan1/Downloads/GPT修改意见_电工技术学报稿_依据三份审阅.md')
TEXT=Path('C:/Users/xuan1/Downloads/稿件编号文本_电工技术学报模板重排稿_20261020.txt')
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
def xp(n,p):return etree.XPath(p,namespaces=NS)(n)
def sh(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def stream(p):
 s='';mm=[]
 for c in p._p:
  if etree.QName(c).localname in ('oMath','oMathPara'):
   s+=f'⟪M{len(mm)}⟫';mm.append(''.join(xp(c,'.//m:t/text()')))
  elif etree.QName(c).localname!='pPr':s+=''.join(xp(c,'.//w:t/text()'))
 return s,mm
def body_count(doc):
 active=False;ss=[]
 for p in doc.paragraphs:
  t=''.join(xp(p._p,'.//w:t/text()'))
  if re.match(r'^0\s*引言',t):active=True
  if t=='参考文献':active=False
  if active and not re.match(r'^(图\d|Fig\.|表\d|Tab\.|注：)',t):
   t=re.sub('【[^】]*】','',t);ss.append(t)
 return len(re.findall('[\u4e00-\u9fff]',''.join(ss)))

if __name__=='__main__':
 data={}
 for k,p in [('source',SOURCE),('template',TEMPLATE)]:
  d=Document(p)
  data[k]={'path':str(p),'sha256':sh(p),'paragraphs':[{'id':i,'stream':stream(x)[0],'math':stream(x)[1],'style':x.style.style_id} for i,x in enumerate(d.paragraphs,1)],'body_Han':body_count(d),'math_count':len(xp(d._element,'.//m:oMath')),'tables':len(d.tables),'images':len(d.inline_shapes)}
 raw={int(n):v for n,v in re.findall(r'^\[P(\d+)\] (.*)$',TEXT.read_text(encoding='utf-8-sig'),re.M)}
 assert len(raw)==len(data['source']['paragraphs'])
 mismatches=[]
 for row in data['source']['paragraphs']:
  tx=re.sub('⟦.*?⟧','',raw[row['id']]).replace('[图]','')
  old=re.sub(r'⟪M\d+⟫','',row['stream'])
  if re.sub(r'\s+','',tx)!=re.sub(r'\s+','',old):mismatches.append(row['id'])
 data['numbered_text_mismatches']=mismatches
 data['guide_sha256']=sh(GUIDE);data['text_sha256']=sh(TEXT)
 (ROOT/'input_inventory.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 (ROOT/'source_streams.txt').write_text('\n'.join(f"P{x['id']:03} {x['stream']}"+('\n '+' | '.join(x['math']) if x['math'] else '') for x in data['source']['paragraphs']),encoding='utf8')
 mat=ROOT/'materials';mat.mkdir(exist_ok=True)
 records=[]
 for batch in ('phase94','phase95'):
  folder=PRIOR/'review_packet/PI_training'/batch
  def load(name):
   with (folder/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
  tr=load('training.csv');gr=load('candidate_grid.csv');sel=load('selection.csv')[0]
  assert len(tr)==48 and len(gr)==12
  candidates=[]
  for i,g in enumerate(gr):
   rs=tr[4*i:4*i+4]
   recomputed=[float(r['angle_rmse_deg'])/.1+.2*float(r['capacity_share_rms_Nm'])/2000+.05*float(r['tau_peak_Nm'])/80000+100*float(r['failure']) for r in rs]
   assert all(abs(v-float(r['cost']))<1e-10 for v,r in zip(recomputed,rs))
   candidates.append({'batch':batch,'choice':int(g['choice']),'Kp':float(g['Kp_dimensionless']),'Ki':float(g['Ki_per_second']),
      'mean_cost':statistics.mean(float(r['cost']) for r in rs),'RMS_Nm':statistics.mean(float(r['capacity_share_rms_Nm']) for r in rs),
      'flagged':sum(int(r['failure']) for r in rs),'numeric_failure':sum(int(r['numeric_failure']) for r in rs),
      'current_failure':sum(int(r['current_failure']) for r in rs),'speed_failure':sum(int(r['speed_failure']) for r in rs),
      'n':len(rs),'CSV_data_rows':[4*i+1,4*i+4],'CSV_physical_lines':[4*i+2,4*i+5]})
  assert min(candidates,key=lambda x:x['mean_cost'])['choice']==int(sel['choice'])
  records.extend(candidates)
  out=mat/'M2'/batch;shutil.copytree(folder,out,dirs_exist_ok=True)
 (mat/'M2_candidates_verified.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
 selected=[next(x for x in records if x['batch']=='phase94' and x['Kp']==.05 and x['Ki']==3)]
 subset=[x for x in records if x['batch']=='phase94' and x['Ki']==27]
 selected.append({'batch':'phase94','choice':[x['choice'] for x in subset],'Kp':'原网格四值','Ki':27,'mean_cost':statistics.mean(x['mean_cost'] for x in subset),'RMS_Nm':statistics.mean(x['RMS_Nm'] for x in subset),'flagged':16,'numeric_failure':0,'current_failure':16,'speed_failure':16,'n':16,'batch_n':48,'source_rows':[x['CSV_data_rows'] for x in subset]})
 selected.extend(next(x for x in records if x['batch']=='phase95' and x['Kp']==p and x['Ki']==i) for p,i in ((0,0),(.01,0),(.05,3)))
 (mat/'M2_table7_rows.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2),encoding='utf8')
 meta=json.loads((PRIOR/'review_packet/PI_training/phase94/metadata.json').read_text(encoding='utf8'))
 m8={'material':'M8','basis':'既有metadata.json及run_phase94.m第10行、正式test循环','ids':meta['ids'],'translated':['同外环静态分配','动态分配','同观测器直接转矩PI分配'],'paired_N':meta['paired_N'],'source_metadata_sha256':sh(PRIOR/'review_packet/PI_training/phase94/metadata.json'),'source_run_sha256':sh(PRIOR/'review_packet/PI_training/phase94/run_phase94.m')}
 (mat/'M8_verified_methods.json').write_text(json.dumps(m8,ensure_ascii=False,indent=2),encoding='utf8')
 print(json.dumps({'source_sha':data['source']['sha256'],'source_paragraphs':len(raw),'body_Han':data['source']['body_Han'],'numbered_text_mismatches':mismatches,'template_sha':data['template']['sha256'],'table7_rows':selected,'M8':meta['ids']},ensure_ascii=False))
