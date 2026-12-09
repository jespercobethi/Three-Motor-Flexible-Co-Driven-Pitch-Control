from pathlib import Path
import csv,json,hashlib,math,zipfile

OUT=Path(r'D:\三电机Origin绘图数据_20261011');SRC=Path(r'D:\三电机论文复现包_20261011')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
M=json.loads((OUT/'DATA_MANIFEST.json').read_text(encoding='utf-8'))
for rel,expected in M['source_sha256'].items():assert sha(SRC/rel)==expected,rel
checks=[]
def check(name,success,detail):
 assert success,(name,detail);checks.append(dict(name=name,pass_check=True,detail=detail))

for folder,label,N,rawname,ids in [
 ('01_主试验N200','main',200,'raw_samples.csv',['master_capacity_pi','v2_capacity_adapted','balance_capacity_pi','static_capacity_ladrc','dynamic_capacity_ladrc']),
 ('02_直接力矩PI对照N40','phase94',40,'raw_samples.csv',['static_capacity_ladrc','dynamic_capacity_ladrc','observer_torque_pi_v1']),
 ('03_回算记忆对照N40','phase95',40,'raw_samples.csv',['dynamic_capacity_ladrc','observer_torque_pi_v1','observer_torque_pi_v2_ext']),
 ('04_真正纯前馈对照N40','phase96',40,'raw_samples.csv',['dynamic_capacity_ladrc','observer_torque_pi_v2_ext','capacity_feedforward_v3'])]:
 raw=read(OUT/folder/rawname);by={(r['case_id'],r['method_id']):r for r in raw}
 for stem,metric in [('angle','angle_rmse_deg'),('share','capacity_share_rms_Nm')]:
  wide=read(OUT/folder/(stem+'_raw_wide.csv'))
  good=len(wide)==N and all(w[method]==by[w['case_id'],method][metric] for w in wide for method in ids)
  check(label+'_'+stem+'_wide_exact_values',good,dict(rows=N,methods=len(ids)))
  ci=read(OUT/folder/(stem+'_paired_CI.csv'));scale=1e6 if stem=='angle' else 1.
  for row in ci:
   v,lo,hi=[float(row[k]) for k in ['estimate_raw','CI_low_raw','CI_high_raw']]
   assert math.isclose(float(row['estimate_display']),v*scale,rel_tol=1e-12,abs_tol=1e-12)
   assert math.isclose(float(row['error_minus']),(v-lo)*scale,rel_tol=1e-12,abs_tol=1e-12)
   assert math.isclose(float(row['error_plus']),(hi-v)*scale,rel_tol=1e-12,abs_tol=1e-12)
   assert float(row['error_minus'])>=0 and float(row['error_plus'])>=0
  check(label+'_'+stem+'_CI_display_lengths',True,dict(rows=len(ci),reestimated=False))

events=read(OUT/'01_主试验N200/paired_outcomes.csv')
check('counterexamples_retained',sum(int(r['dynamic_angle_worse_than_static']) for r in events)==56 and
      sum(int(r['dynamic_share_worse_than_master']) for r in events)==87,dict(angle_worse=56,master_share_worse=87,denominator=200))
traces=OUT/'05_正常工况两条曲线'
status=json.loads((traces/'EXPORT_SUCCESS.json').read_text(encoding='utf-8'))
check('saved_normal_MAT_export',status['case_id']=='test_001' and status['class']=='normal' and
      not status['simulation_executed'] and not status['bootstrap_executed'],status)
expected_rows={k:60001 for k in ['tracking','instantaneous_share','branch_torque','motor_speed','current_static','current_dynamic']}
expected_rows.update(voltage_static=60000,voltage_dynamic=60000,motion_static=6000,motion_dynamic=6000)
trace_outputs=[]
for stem,N in expected_rows.items():
 path=traces/(stem+'.csv');count=0;prev=None;fields=None
 with path.open(encoding='utf-8-sig',newline='') as f:
  reader=csv.DictReader(f);fields=reader.fieldnames
  for row in reader:
   count+=1;t=float(row['time_s']);assert prev is None or t>prev;prev=t
   assert all(math.isfinite(float(v)) for v in row.values()),(stem,count)
   if stem.startswith('current'):
    for i in range(1,4):
     assert math.isclose(float(row[f'I_magnitude_{i}_A']),math.hypot(float(row[f'id_{i}_A']),float(row[f'iq_{i}_A'])),rel_tol=1e-10,abs_tol=1e-9)
   if stem=='instantaneous_share':
    for label in ['static','dynamic']:
     expected=math.sqrt(sum(float(row[f'{label}_share_error_{i}_Nm'])**2 for i in range(1,4))/3)
     assert math.isclose(float(row[f'{label}_instantaneous_share_RMS_Nm']),expected,rel_tol=1e-10,abs_tol=1e-8)
   if stem.startswith('motion'):
    for i in range(1,4):
     assert math.isclose(float(row[f'observer_error_{i}_Nm']),float(row[f'estimated_tau_{i}_Nm'])-float(row[f'true_tau_{i}_Nm']),rel_tol=1e-9,abs_tol=1e-8)
 check(stem+'_grid_and_numeric_values',count==N,dict(rows=count,last_time_s=prev))
 trace_outputs.append(dict(path='05_正常工况两条曲线/'+stem+'.csv',rows=count,columns=fields,sha256=sha(path)))

package_manifest=json.loads((SRC/'package_manifest.json').read_text(encoding='utf-8'))
known={r['path']:r['sha256'] for r in package_manifest['files']}
extra_sources=[f'evidence/authority_run/replay/job_{j:06d}_raw.mat' for j in [4,5]]+[
 'evidence/supporting/s5_review_20260929_214704_711/extended_metrics.csv',
 'evidence/supporting/s5_review_20260929_214704_711/failure_analysis.csv',
 'evidence/supporting/capacity_stress_20260929_213700_481/metrics.csv']
for rel in extra_sources:
 value=sha(SRC/rel);assert value==known[rel],rel;M['source_sha256'][rel]=value
M['prepared_csvs']+=trace_outputs
M.update(prepared_csv_count=len(M['prepared_csvs']),trace_export='existing_saved_MAT_loaded_and_converted_successfully',
         matlab_executed_for_file_conversion=True,simulation_executed=False,bootstrap_recomputed=False,
         trace_case='test_001 normal only',trace_transformations=status['derivations'])
(OUT/'DATA_MANIFEST.json').write_text(json.dumps(M,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'DATA_QA.json').write_text(json.dumps(dict(status='PASS',checks=checks,
    csv_count=len(M['prepared_csvs']),source_hash_count=len(M['source_sha256']),
    matlab_used_only_to_load_saved_MAT_and_export_CSV=True,simulation_executed=False,
    CI_reestimated=False,Origin_launched=False,missing_full_four_class_trajectories=True),ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'DATA_QA.md').write_text('''# 数据整理核验

日期：2026-10-11。43个CSV已经写出，来自13份原统计CSV以及2份保存的正常工况重放MAT；历史诊断/压力的3份CSV另作为清单依据，未混入正式样本。

主/补充阶段的宽表逐单元保持原指标；配对CI仅复制已有区间并计算显示倍率及上下误差长度。反例56/200与87/200保留。状态曲线60001行、区间电压60000行、运动诊断6000行；时间严格递增，数值有限，dq幅值、瞬时份额RMS及观测误差列的算术一致性通过。

MATLAB R2021b只加载保存的MAT和写CSV，导出明确SUCCESS、进程exit0；未运行模型、控制器、选参、QP或bootstrap。退出时有Settings相关诊断，保存在stderr日志；文件导出与本轮独立数据核验均通过，未据此宣称整个MATLAB运行环境修复。

18个来源文件的SHA与现存原件/复现包清单一致。两条时间数据只代表正常test_001，不替代完整四类8条原轨迹；没有图像取点、插值、降采样、平滑或删点。表内NaN保留为缺失，不填0。未启动Origin，也未生成OPJU或对Origin图形做渲染验证。
''',encoding='utf-8')
(OUT/'README.md').write_text('''# Origin手动绘图数据

先打开[Origin绘图清单与数据说明](Origin绘图清单与数据说明.md)。快速目录为[图表数据清单](图表数据清单.csv)。

- 01：主试验200组五方法。
- 02：直接力矩PI独立40组。
- 03：回算记忆独立40组。
- 04：真正纯前馈独立40组。
- 05：保存的正常test_001静态/动态两条曲线。

共43个CSV，供你导入Origin手动绘图。方法图例与字段单位有独立对照表。先做主要指标分布、主要配对CI、纯前馈40组和反例，再按论证需要选择其他图。原始数据未改，未重跑仿真，原CI未重算。

四类完整轨迹仍缺原始数据，本套05只能画正常工况。CSV的来源、行数和SHA见DATA_MANIFEST；核验见DATA_QA。默认不要运行export_origin_traces.m，它是本轮文件转换留痕，已有输出时会拒绝覆盖。
''',encoding='utf-8')
archive=OUT.with_suffix('.zip');assert not archive.exists()
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for f in sorted(OUT.rglob('*')):
  if f.is_file():z.write(f,Path(OUT.name)/f.relative_to(OUT))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None;entries=len(z.infolist())
print(json.dumps(dict(output=str(OUT),csv_count=len(M['prepared_csvs']),checks_passed=len(checks),
       source_hashes_verified=len(M['source_sha256']),archive=str(archive),zip_entries=entries,
       zip_bytes=archive.stat().st_size,zip_sha256=sha(archive)),ensure_ascii=False))
