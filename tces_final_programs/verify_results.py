"""Recompute paired descriptive claims from frozen CSVs; no bootstrap rerun."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def verify(root, out):
    records = []
    for label, expected_n, expected_k in [('N200',200,5),('PI40',40,3),('PI_low_grid',40,3),('pureFF40',40,3)]:
        folder = root / label
        rows = read_csv(folder/'paired_metrics.csv')
        methods = sorted({r['method_id'] for r in rows})
        cases = sorted({r['case_id'] for r in rows})
        assert len(cases)==expected_n and len(methods)==expected_k and len(rows)==expected_n*expected_k
        lookup = {(r['case_id'],r['method_id']):r for r in rows}
        assert len(lookup)==len(rows)
        comparisons = []
        for r in read_csv(folder/'paired_comparisons.csv'):
            if r.get('cohort','all_outcomes_finite_pairs') != 'all_outcomes_finite_pairs':
                continue
            a = r.get('methodA',r.get('dynamicMethod'))
            b = r.get('methodB',r.get('comparatorMethod'))
            metric = r['metric']
            delta = [float(lookup[(c,a)][metric])-float(lookup[(c,b)][metric]) for c in cases]
            assert all(math.isfinite(v) for v in delta)
            mean = statistics.mean(delta)
            assert math.isclose(mean,float(r['meanDifference']),rel_tol=1e-10,abs_tol=1e-9)
            comparisons.append({'a':a,'b':b,'metric':metric,'paired_n':len(delta),'recomputed_mean_difference':mean,
                                'saved_CI95':[float(r['ciLower95']),float(r['ciUpper95'])],
                                'CI_source':'Frozen original MATLAB bootstrap output; not recalculated here.'})
        record = {'experiment':label,'status':'PASS','paired_n':expected_n,'methods':methods,'rows':len(rows),'comparisons':comparisons}
        if label=='N200':
            metrics = {}
            for method in methods:
                group = [r for r in rows if r['method_id']==method]
                metrics[method] = {'angle_RMSE_mean':statistics.mean(float(r['angle_rmse_deg']) for r in group),
                                   'share_RMS_mean':statistics.mean(float(r['capacity_share_rms_Nm']) for r in group)}
                finite = [(float(r['solver_p95_ms']),r['case_id']) for r in group if math.isfinite(float(r['solver_p95_ms']))]
                if finite:
                    value, case = max(finite)
                    metrics[method]['max_trajectory_solver_P95_ms'] = value
                    metrics[method]['max_case'] = case
            dynamic = metrics['dynamic_capacity_ladrc']
            static = metrics['static_capacity_ladrc']
            assert round(dynamic['max_trajectory_solver_P95_ms'],4)==1.1445
            assert round(static['max_trajectory_solver_P95_ms'],4)==1.2868
            assert dynamic['max_case']==static['max_case']=='test_039'
            reduction = 100*(1-dynamic['share_RMS_mean']/static['share_RMS_mean'])
            angle_reduction = 100*(1-dynamic['angle_RMSE_mean']/metrics['master_capacity_pi']['angle_RMSE_mean'])
            assert round(reduction,2)==33.08 and round(angle_reduction,2)==54.02
            record.update(method_metrics=metrics,share_reduction_percent=reduction,angle_reduction_vs_master_percent=angle_reduction)
        records.append(record)
    result = {'status':'PASS','experiments':records,'pooling':'Four independent cohorts remain separate.',
              'scope':'CSV readback and descriptive arithmetic only; no new simulation or bootstrap.'}
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':'PASS','experiments':len(records),'out':str(out)},ensure_ascii=False))
    return result


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser()
    ap.add_argument('--root',type=Path,default=Path(__file__).resolve().parent/'MATLAB')
    ap.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'output/统计复核.json')
    args=ap.parse_args()
    verify(args.root,args.out)
