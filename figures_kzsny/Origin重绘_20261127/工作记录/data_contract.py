"""Record every provided plot column and the exact display selections."""
from pathlib import Path
import json,hashlib,subprocess
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];DATA=ROOT/'data';WORK=ROOT/'工作记录'
records=[]
for p in sorted(DATA.glob('*.csv')):
    d=pd.read_csv(p,float_precision='round_trip');cols=[]
    for c in d:
        role='retain_not_render';reason='Retained source context not shown in the supplied figure.'
        if p.name=='branch_frequency_response.csv':
            if c=='w_rad_s' or c in ['G_nom_mag','G_stiff_mag','G_soft_mag','G_mismatch_mag']:role='render_primary';reason='Original frequency axis or magnitude curve.'
        elif p.name.startswith('grid_v2_lam'):
            if c in ['Tp_ms','va_share']:role='render_primary';reason='Validation horizon/performance curve, using original va_fail==0 rule.'
            elif c in ['lambda','va_fail']:role='support_only';reason='Series identity or original finite/failure selection; excluded rows remain in raw sheet.'
        elif p.name=='error_decomposition_summary.csv':
            if c in ['obs_total_rms_Nm','obs_common_rms_Nm','obs_diff_rms_Nm','zoh30_diff_k_rms_Nm','pred30_diff_k_rms_Nm']:role='render_primary';reason='Five supplied All_N200 summary values; no recalculation.'
            elif c in ['group','n']:role='support_only';reason='Select pre-existing All_N200 row and identify sample count.'
        elif p.name=='summary_10methods_fresh_N200.csv':
            if c in ['angle_rmse_mean_deg','share_rms_mean_Nm']:role='render_primary';reason='Exactly ten original mean points.'
            elif c in ['method_id','label','n']:role='support_only';reason='Original method identity, readable M1-M10 display mapping and N200 context.'
        elif p.name=='paired_comparisons_v2_holm_fresh_N200.csv':
            if c in ['mean_diff','ci_lo_95','ci_hi_95']:role='render_primary';reason='Seven original comparator rows, metric capacity_share_rms_Nm; preserve asymmetric endpoints.'
            elif c in ['comparator','metric']:role='support_only';reason='Original seven-comparator/one-metric selection; all 27 source rows retained.'
        elif p.name=='heavyload_states_all_points.csv':
            role='render_primary';reason='Full 60001-point original-case replay signal; no agent downsampling.'
            if c in ['Share_1_Nm','Target2_Nm']:role='support_only';reason='Not displayed separately in the supplied figure. Target2 is verified identical to Target1; original combined target label retained.'
        elif p.name=='heavyload_control_all_points.csv':role='render_primary';reason='All 6000 original control-time values, no interpolation or artificial endpoint.'
        elif p.name=='single_case_replay_checks.csv':role='support_only';reason='Verification against pre-existing same-case metrics, not an additional main experiment.'
        cols.append({'column':c,'disposition':role,'reason':reason})
    records.append({'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'rows':len(d),'column_decisions':cols})
state=pd.read_csv(DATA/'heavyload_states_all_points.csv',float_precision='round_trip')
assert (state['Target1_Nm']==state['Target2_Nm']).all()
result={'all_columns_classified_once':True,'uncertain_items':[],'sources':records,'selections':['Figure 3(a) original frequency viewport 2 to 200 rad/s, all400 CSV rows retained','Figure 3(b) original All_N200 group only','Figure 3(c) va_fail==0, exactly matching original generator; failed rows remain in raw sheets','Figure 4(b) original seven comparators and supplied capacity_share_rms_Nm confidence intervals','Figure 5 same fresh_003 frozen case; verified against existing five method summary rows; full point export replaces only the former display sampling step'], 'allowed_transforms':['radians to degrees in original MATLAB export','N.m divided by 1000 for time-domain torque display','text-label relocation only; no movement of quantitative scatter points'],'new_confidence_intervals':False,'smoothing':False,'new_N200_runs':False,'target_1_2_exactly_equal':True}
(WORK/'data_understanding.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
cli=str(Path.home()/'.codex/skills/editaplot/editaplot.cmd')
for name,kind,mapping in [
 ('branch_frequency_response.csv','trend',{'assignments':{c:'x' if c=='w_rad_s' else 'series' if c in ['G_nom_mag','G_stiff_mag','G_soft_mag','G_mismatch_mag'] else 'ignored' for c in pd.read_csv(DATA/'branch_frequency_response.csv').columns}}),
 ('summary_10methods_fresh_N200.csv','scatter',{'assignments':{c:'x' if c=='angle_rmse_mean_deg' else 'series' if c=='share_rms_mean_Nm' else 'ignored' for c in pd.read_csv(DATA/'summary_10methods_fresh_N200.csv').columns}})]:
    stem=Path(name).stem;mf=WORK/(stem+'_mapping.json');mf.write_text(json.dumps(mapping),encoding='utf-8')
    for step,args in [('start',['--intent','Faithful journal figure redraw; supplied precomputed values only']),('understand',['--template-id',kind,'--mapping-json',str(mf)])]:
        x=subprocess.run([cli,step,str(DATA/name),*args],capture_output=True,text=True,encoding='utf-8',errors='replace')
        (WORK/(stem+'_'+step+'.json')).write_text(x.stdout+'\n'+x.stderr,encoding='utf-8')
        print(step,stem,'exit',x.returncode,flush=True)
print('DATA_SEMANTICS_RECORDED',len(records))
