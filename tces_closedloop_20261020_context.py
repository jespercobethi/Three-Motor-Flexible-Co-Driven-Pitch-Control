from pathlib import Path
from tces_restore_20261020 import OUT as SOURCE,NS,xp,stream,text,sh,can
from docx import Document
import json,csv,shutil,statistics
ROOT=SOURCE.parent.parent/'正文恢复稿闭环修正_20261020'
ROOT.mkdir(exist_ok=True)
GUIDE=Path('C:/Users/xuan1/Downloads/GPT修改指令_正文恢复稿闭环修正.md')
TEXT=Path('C:/Users/xuan1/Downloads/稿件编号文本_电工技术学报正文恢复稿_20261020.txt')
M2=SOURCE.parent.parent/'依据修改意见精修与模板副本_20261020/materials/M2'
M9=Path('D:/Three motors journal/results/s6_observer_pi_full_20261008_171009_307')
OUT=ROOT/'三电机共驱叶片变桨协调控制仿真研究_电工技术学报_闭环文字修正稿_20261020.docx'

def loadcsv(p):
 with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))

def prepare_materials():
 mat=ROOT/'materials';mat.mkdir(exist_ok=True)
 provenance=[]
 for folder,names,dest in [(M9,['metadata.json','selection.csv','method_summary.csv','paired_comparisons.csv','source_freeze_verified.txt'],'M9'),
 (M2/'phase94',['metadata.json','training.csv','candidate_grid.csv','selection.csv','frozen_seed_manifest.csv'],'M2/phase94'),
 (M2/'phase95',['metadata.json','training.csv','candidate_grid.csv','selection.csv','frozen_seed_manifest.csv'],'M2/phase95')]:
  destdir=mat/dest;destdir.mkdir(parents=True,exist_ok=True)
  for name in names:
   src=folder/name;target=destdir/name;shutil.copy2(src,target)
   provenance.append({'source':str(src),'copy':str(target.relative_to(ROOT)),'sha256':sh(src)})
 assert sh(M9/'metadata.json')==sh(M2/'phase94/metadata.json')
 assert sh(M9/'selection.csv')==sh(M2/'phase94/selection.csv')
 summary=loadcsv(M9/'method_summary.csv');comparisons=loadcsv(M9/'paired_comparisons.csv')
 selected={}
 for key,method in [('static','static_capacity_ladrc'),('dynamic','dynamic_capacity_ladrc'),('PI','observer_torque_pi_v1')]:
  selected[key]=next((dict(r,physical_line=i+2) for i,r in enumerate(summary) if r['method']==method and r['metric']=='capacity_share_rms_Nm'))
 pairs=[]
 for i,r in enumerate(comparisons):
  if r['cohort']=='all_outcomes_finite_pairs' and r['metric']=='capacity_share_rms_Nm':pairs.append(dict(r,physical_line=i+2))
 assert all(r['finiteN']=='40' for r in selected.values())
 # No subtraction and no new uncertainty intervals: use stored results only.
 assert not any(r['dynamicMethod']=='static_capacity_ladrc' and r['comparatorMethod']=='observer_torque_pi_v1' for r in comparisons)
 train=[]
 for batch in ('phase94','phase95'):
  rows=loadcsv(M2/batch/'training.csv');grid=loadcsv(M2/batch/'candidate_grid.csv');selection=loadcsv(M2/batch/'selection.csv')[0]
  assert len(rows)==48 and len(grid)==12
  candidates=[]
  for i,g in enumerate(grid):
   rr=rows[i*4:i*4+4]
   candidates.append({'Kp':g['Kp_dimensionless'],'Ki':g['Ki_per_second'],'cost':statistics.mean(float(r['cost']) for r in rr),'RMS':statistics.mean(float(r['capacity_share_rms_Nm']) for r in rr),'flags':sum(int(r['failure']) for r in rr),'numeric':sum(int(r['numeric_failure']) for r in rr),'CSV_physical_lines':[i*4+2,i*4+5]})
  best=min(candidates,key=lambda x:x['cost'])
  assert abs(best['cost']-float(selection['training_cost']))<1e-12
  train.append({'batch':batch,'selection':selection,'candidates':candidates,'flags':sum(int(r['failure']) for r in rows),'n':48})
 data={'M9':{'original_method_summary':selected,'stored_pairs':pairs,'static_minus_PI_interval':'not present in stored summary; not computed'},'M2':train,'provenance':provenance,'new_simulations':0,'new_bootstraps':0,'new_percentages_or_pair_differences':0}
 (mat/'evidence.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
 return data

if __name__=='__main__':
 d=prepare_materials()
 print(json.dumps({'M9_static_mean':d['M9']['original_method_summary']['static']['mean'],'M9_stored_pairs':len(d['M9']['stored_pairs']),'M2_batches':len(d['M2']),'new_statistics':False},ensure_ascii=False))
