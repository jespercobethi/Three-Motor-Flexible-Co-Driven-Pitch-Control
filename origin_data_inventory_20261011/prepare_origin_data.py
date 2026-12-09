from pathlib import Path
import csv, hashlib, json, shutil, math

SRC=Path(r'D:\三电机论文复现包_20261011')
OUT=Path(r'D:\三电机Origin绘图数据_20261011')
WORK=Path(__file__).resolve().parent
if OUT.exists(): raise RuntimeError('Refusing to overwrite an existing output folder.')
OUT.mkdir()
sources={}; outputs=[]
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def read(rel):
 p=SRC/rel; sources[rel]=sha(p)
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write_csv(rel,fields,rows):
 p=OUT/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
 outputs.append(dict(path=rel,rows=len(rows),columns=fields,sha256=sha(p)))
def copy(rel,target):
 p=SRC/rel;sources[rel]=sha(p);q=OUT/target;q.parent.mkdir(parents=True,exist_ok=True)
 shutil.copy2(p,q);assert sha(q)==sources[rel]
 with q.open(encoding='utf-8-sig',newline='') as f:r=list(csv.DictReader(f))
 outputs.append(dict(path=target,rows=len(r),columns=list(r[0]),sha256=sha(q)))
 return r
def number(x):return format(float(x),'.17g')

methods={
 'master_capacity_pi':'容量投影主从PI',
 'v2_capacity_adapted':'容量投影速度偏差耦合',
 'balance_capacity_pi':'容量投影名义力矩均衡PI',
 'static_capacity_ladrc':'强静态协调分配',
 'dynamic_capacity_ladrc':'动态预测协调分配',
 'observer_torque_pi_v1':'同观测器直接力矩PI',
 'observer_torque_pi_v2_ext':'零误差增益回算记忆版',
 'capacity_feedforward_v3':'真正纯前馈v3'}
stages=[
 ('01_主试验N200','main',200,'evidence/authority_run/rebuilt_paired_metrics.csv','evidence/authority_run/paper',list(methods)[:5]),
 ('02_直接力矩PI对照N40','phase94',40,'evidence/authority_run/paper/phase94_n40/paired_metrics_copy.csv','evidence/authority_run/paper/phase94_n40',
  ['static_capacity_ladrc','dynamic_capacity_ladrc','observer_torque_pi_v1']),
 ('03_回算记忆对照N40','phase95',40,'evidence/authority_run/paper/phase95_n40/paired_metrics_copy.csv','evidence/authority_run/paper/phase95_n40',
  ['dynamic_capacity_ladrc','observer_torque_pi_v1','observer_torque_pi_v2_ext']),
 ('04_真正纯前馈对照N40','phase96',40,'evidence/authority_run/paper/phase96_n40/paired_metrics_copy.csv','evidence/authority_run/paper/phase96_n40',
  ['dynamic_capacity_ladrc','observer_torque_pi_v2_ext','capacity_feedforward_v3'])]
datasets={}
for folder,label,N,rawrel,refrel,ids in stages:
 rows=copy(rawrel,folder+'/raw_samples.csv'); datasets[label]=rows
 by={(r['case_id'],r['method_id']):r for r in rows}
 assert len(by)==len(rows)==N*len(ids)
 cases=list(dict.fromkeys(r['case_id'] for r in rows));assert len(cases)==N
 summary=read(refrel+'/method_summary.csv');paired=read(refrel+'/paired_comparisons.csv')
 for metric,stem,unit,scale in [('angle_rmse_deg','angle','deg',1e6),('capacity_share_rms_Nm','share','Nm',1.)]:
  wide=[]
  for i,case in enumerate(cases,1):
   r={'sample_index':i,'case_id':case}
   r.update({method:by[case,method][metric] for method in ids});wide.append(r)
  write_csv(folder+'/'+stem+'_raw_wide.csv',['sample_index','case_id']+ids,wide)
  stats=[]
  for i,method in enumerate(ids,1):
   s=next(x for x in summary if x['method']==method and x['metric']==metric)
   stats.append(dict(method_index=i,method_id=method,method_name=methods[method],unit=unit,
    N_total=s['totalN'],N_finite=s['finiteN'],mean=s['mean'],sample_SD=s['std'],p5=s['p5'],median=s['p50'],p95=s['p95']))
  write_csv(folder+'/'+stem+'_summary.csv',list(stats[0]),stats)
  effects=[]
  for p in paired:
   if p['metric']!=metric or p['cohort']!='all_outcomes_finite_pairs':continue
   A=p.get('methodA',p.get('dynamicMethod'));B=p.get('methodB',p.get('comparatorMethod'))
   mean,low,high=[float(p[k]) for k in ['meanDifference','ciLower95','ciUpper95']]
   assert low<=mean<=high
   effects.append(dict(comparison_index=len(effects)+1,method_A=A,method_B=B,
    comparison_name=methods[A]+' 减 '+methods[B],comparison_kind=p['comparisonKind'],
    N_pairs=p['finitePairs'],estimate_raw=number(mean),CI_low_raw=number(low),CI_high_raw=number(high),raw_unit=unit,
    estimate_display=number(mean*scale),CI_low_display=number(low*scale),CI_high_display=number(high*scale),
    error_minus=number((mean-low)*scale),error_plus=number((high-mean)*scale),
    display_unit='1e-6 deg' if scale==1e6 else unit,bootstrap_seed=p['bootstrapSeed'],
    bootstrap_replicates=p['bootstrapReplicates'],coverage=p['coverage']))
  write_csv(folder+'/'+stem+'_paired_CI.csv',list(effects[0]),effects)

rows=datasets['main'];cases=list(dict.fromkeys(r['case_id'] for r in rows));by={(r['case_id'],r['method_id']):r for r in rows}
scatter=[]
for i,case in enumerate(cases,1):
 a=by[case,'static_capacity_ladrc'];d=by[case,'dynamic_capacity_ladrc'];m=by[case,'master_capacity_pi']
 scatter.append(dict(sample_index=i,case_id=case,class_from_frozen_protocol=(i-1)%4+1,
  static_angle_RMSE_deg=a['angle_rmse_deg'],dynamic_angle_RMSE_deg=d['angle_rmse_deg'],
  master_share_RMS_Nm=m['capacity_share_rms_Nm'],static_share_RMS_Nm=a['capacity_share_rms_Nm'],dynamic_share_RMS_Nm=d['capacity_share_rms_Nm'],
  dynamic_minus_static_angle_deg=number(float(d['angle_rmse_deg'])-float(a['angle_rmse_deg'])),
  dynamic_minus_static_share_Nm=number(float(d['capacity_share_rms_Nm'])-float(a['capacity_share_rms_Nm'])),
  dynamic_minus_master_share_Nm=number(float(d['capacity_share_rms_Nm'])-float(m['capacity_share_rms_Nm'])),
  dynamic_angle_worse_than_static=int(float(d['angle_rmse_deg'])>float(a['angle_rmse_deg'])),
  dynamic_share_worse_than_master=int(float(d['capacity_share_rms_Nm'])>float(m['capacity_share_rms_Nm']))))
assert sum(r['dynamic_angle_worse_than_static'] for r in scatter)==56
assert sum(r['dynamic_share_worse_than_master'] for r in scatter)==87
write_csv('01_主试验N200/paired_outcomes.csv',list(scatter[0]),scatter)
copy('evidence/authority_run/paper/constraint_cost_profile.csv','01_主试验N200/constraint_cost_profile.csv')
write_csv('方法名称对照.csv',['method_id','legend_name_zh'],[dict(method_id=k,legend_name_zh=v) for k,v in methods.items()])

definitions={
 'angle_rmse_deg':('deg','角度全窗RMSE','主要Y'), 'capacity_share_rms_Nm':('Nm','按报告容量份额的支路输出力矩偏差全窗RMS','主要Y'),
 'angle_peak_deg':('deg','全窗最大绝对角度误差','可选Y'), 'final_error_deg':('deg','末时刻绝对角度误差','可选Y'),
 'tail_rmse_deg':('deg','末1秒角度RMSE','可选Y'), 'share_rms_Nm':('Nm','相对三支路算术均值的等分力矩偏差RMS','可选Y，不能替代capacity_share_rms_Nm'),
 'tau_peak_Nm':('Nm','实际支路传递力矩绝对峰值','可选Y'), 'current_peak_A':('A','dq电流合成幅值峰值','可选Y'),
 'voltage_peak_V':('V','dq施加电压合成幅值峰值','可选Y'), 'motor_speed_peak_rpm':('rpm','电机转速绝对峰值','可选Y'),
 'saturation_fraction':('fraction','全部三驱区间电压限幅比例','可选Y'),
 'current_excess_A':('A','相对名义Imax的最大超限，非真实随时间容量指标','保留，优先用true_current_excess_peak_A'),
 'true_current_excess_peak_A':('A','相对仿真真实局部容量的全时刻瞬时超限最大值','约束Y'),
 'true_current_excess_after_grace_A':('A','排除冻结暂态宽限窗后的超限最大值','约束Y'),
 'excess_integral_A_s':('A*s','正电流超限三支路时间积分和','可选Y'),
 'local_reference_violation_A':('A','本地已施加iq参考相对局部真实容量的超限','可选Y'),
 'drive_limit_delay_A':('A','上层请求与本地限幅参考差的峰值','可选Y'),
 'energy_input_J':('J','冻结采样电功率积分所得净电输入','可选Y，不能直接当效率或节能'),
 'fallback_count':('count','分配回退次数','辅助核查'), 'constraint_residual_Nm':('Nm','分配总和/盒约束残差峰值','辅助核查'),
 'shortfall_impulse_Nms':('Nm*s','总请求与可行总量的绝对短缺积分','可选Y'),
 'solver_p95_ms':('ms','每条轨迹内部求解耗时的P95','计算代价Y，NaN不填零'),
 'observer_rmse_Nm':('Nm','运动拍估计支路力矩与仿真实际支路力矩的RMS偏差','可选Y，传统方法无该字段值时保持NaN'),
 'case_id':('identifier','配对案例身份','辅助核查，不作Y'), 'method_id':('identifier','方法身份','分组标签'),
 'numeric_failure':('0/1','数值失败','辅助核查，保留全部行'), 'optimization_failure':('0/1','优化失败','辅助核查'),
 'current_failure':('0/1','按冻结窗和容差判断的电流失败','辅助核查'), 'voltage_failure':('0/1','电压协议失败','辅助核查'),
 'speed_failure':('0/1','转速筛查失败','辅助核查'), 'tracking_failure':('0/1','跟踪协议失败','辅助核查'),
 'physical_failure':('0/1','物理约束分类并集','辅助核查'), 'failure':('0/1','整体协议失败标志','辅助核查'),
 'status':('text','已有PASS/FAIL记录','辅助核查'), 'cost':('dimensionless','整定/评价目标cost','保留，不作正式性能指标'),
 'wall_seconds':('s','整条离线仿真的墙钟耗时','保留，不作控制单拍实时性指标')}
assert set(definitions)==set(rows[0]),set(rows[0])-set(definitions)
write_csv('字段与单位说明.csv',['source_column','unit','meaning_zh','plot_role'],[
 dict(source_column=k,unit=definitions[k][0],meaning_zh=definitions[k][1],plot_role=definitions[k][2]) for k in rows[0]])

catalog=[
 ['G01','现稿图1，共同叶片三柔性支路结构','结构示意','无','无','无数值数据','需要手动画结构示意，不是Origin统计图'],
 ['G02','现稿图2，控制器信息与分配流程','流程示意','无','无','无数值数据','按原生SVG/论文框图重画，不由曲线数据生成'],
 ['G03','现稿图3，主比较配对差及95%区间','点和非对称误差线','comparison_index','estimate_display，error_minus，error_plus','01_主试验N200/*_paired_CI.csv','只取comparison_kind=primary；角度和Nm分面；加零线'],
 ['G04','现稿图4，四类工况轨迹','时间曲线','time_s','参考/静态/动态角度；瞬时份额偏差','05_正常工况两条曲线/tracking.csv；instantaneous_share.csv','现存两条重放只有test_001正常工况，不能恢复完整四类8条图'],
 ['G05','现稿图5，纯前馈40组对照','散点或按样本序折线','sample_index','各方法列','04_真正纯前馈对照N40/angle_raw_wide.csv；share_raw_wide.csv','样本编号不是时间；三方法配对同一行'],
 ['G06','五方法总体性能分布','箱线和原始散点','方法类别','各方法列，deg或Nm','01_主试验N200/angle_raw_wide.csv；share_raw_wide.csv','每方法200个轨迹指标，不是200个时间点；不删离群点'],
 ['G07','五方法均值和样本标准差','柱或点加SD','method_index/方法类别','mean与sample_SD','01_主试验N200/angle_summary.csv；share_summary.csv','SD不是均值95%CI；与G06二选一避免重复'],
 ['G08','保留逐样本反例','配对散点','static_angle_RMSE_deg或master_share_RMS_Nm','dynamic_angle_RMSE_deg或dynamic_share_RMS_Nm','01_主试验N200/paired_outcomes.csv','加y=x；上方表示动态更差；保留56/200与87/200'],
 ['G09','同观测器直接PI补充对照','分布/配对CI','方法类别或comparison_index','角度、份额指标或配对差','02_直接力矩PI对照N40/*_raw_wide.csv；*_paired_CI.csv','独立40组，主比较dynamic减v1'],
 ['G10','零增益回算记忆补充对照','分布/配对CI','方法类别或comparison_index','角度、份额指标或配对差','03_回算记忆对照N40/*_raw_wide.csv；*_paired_CI.csv','v2_ext仍有回算记忆，不叫纯前馈'],
 ['G11','真正纯前馈附加收益','配对CI','comparison_index','estimate_display及上下误差','04_真正纯前馈对照N40/*_paired_CI.csv','主比较dynamic减v3；不能与前阶段合并样本或累加差值'],
 ['G12','电流超限与宽限窗差异','分组柱/原始分布','method/方法类别','max_instantaneous_current_excess_A；max_after_grace_current_excess_A','01_主试验N200/constraint_cost_profile.csv','A；保留瞬时超限；0协议失败不等于全程无过流'],
 ['G13','分配计算代价','原始点/箱线','静态与动态方法','solver_p95_ms','01_主试验N200/raw_samples.csv','仅比较有定义的两方法，200值/方法；不是最坏单步或硬实时'],
 ['G14','支路实际输出力矩与速度同步','时间曲线','time_s','tau_*_Nm；motor_*_rpm','05_正常工况两条曲线/branch_torque.csv；motor_speed.csv','仅正常test_001；不同轴的Te、U、tau必须区分'],
 ['G15','dq电流和报告/真实容量','时间曲线','time_s','I_magnitude_A与capacity_true_A/capacity_reported_A','05_正常工况两条曲线/current_static.csv；current_dynamic.csv','真实容量仅作离线参照；不是实测额定电流'],
 ['G16','力矩观测误差、请求与短缺','时间曲线','time_s','estimated_tau、true_tau；request、feasible、shortfall','05_正常工况两条曲线/motion_static.csv；motion_dynamic.csv','1ms运动拍；误差来自估计减离线真值，未替控制器增加真值输入'],
 ['G17','dq电压与母线限幅','时间曲线','time_s','voltage_magnitude_V与dc_circle_limit_V','05_正常工况两条曲线/voltage_static.csv；voltage_dynamic.csv','区间输入只有60000行，不补终端指令、不与状态60001行误配'],
 ['G18','附加峰值、短缺、电能等指标','分布或分类散点','方法类别/同案例配对量','angle_peak、tail_rmse、tau_peak、shortfall_impulse、energy_input等','各阶段raw_samples.csv','按字段说明选择，电能比较须同时检查任务跟踪，不能直接宣称效率/寿命提升']]
write_csv('图表数据清单.csv',['graph_id','figure_purpose','chart_type','X','Y_or_error','prepared_files','note'],[
 dict(zip(['graph_id','figure_purpose','chart_type','X','Y_or_error','prepared_files','note'],row)) for row in catalog])
for f in ['export_origin_traces.m']:
 shutil.copy2(WORK/f,OUT/f)
json_manifest=dict(source_root=str(SRC),source_sha256=sources,prepared_csvs=outputs,
 simulation_executed=False,bootstrap_recomputed=False,
 transformations=['CSV复制/按case_id与method_id透视','复制冻结汇总与CI','CI上下误差长度和角度1e6显示换算','配对逐样本差和严格大于反例标志'],
 numeric_CI_reestimated=False,trace_export='pending existing MAT read-only export')
(OUT/'DATA_MANIFEST.json').write_text(json.dumps(json_manifest,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(dict(output=str(OUT),csv_count=len(outputs),source_files=len(sources),graphs_listed=len(catalog)),ensure_ascii=False))
