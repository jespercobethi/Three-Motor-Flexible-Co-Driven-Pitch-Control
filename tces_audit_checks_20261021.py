from __future__ import annotations

import csv
import hashlib
import json
import math
import re
import statistics as st
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile
from lxml import etree

ROOT = Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版/闭环稿独立审阅_20261020')
P = ROOT / 'packet'


def rows(dataset, filename):
    with (P / 'experiments' / dataset / filename).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def main():
    frozen = json.loads((ROOT / 'release' / 'individual_reports_frozen.json').read_text(encoding='utf-8'))
    for r in frozen['reports']:
        assert hashlib.sha256(Path(r['md']).read_bytes()).hexdigest() == r['report_md_sha256']
    output = {'checked_UTC': datetime.now(timezone.utc).isoformat(), 'packet_sha256': frozen['packet_sha256']}
    data = {n: rows(n, 'paired_metrics.csv') for n in ('N200', 'PI40', 'PI_low_grid', 'pureFF40')}
    manifests = {n: rows(n, 'sample_manifest.csv') for n in data}
    output['cohorts'] = {}
    for dataset, rr in data.items():
        grouped = defaultdict(list)
        for r in manifests[dataset]: grouped[r['case_id']].append(r)
        differences = []
        for case, records in grouped.items():
            reference = {k:v for k,v in records[0].items() if k != 'method_id'}
            for record in records[1:]:
                if {k:v for k,v in record.items() if k != 'method_id'} != reference: differences.append(case)
        method_counts = Counter(r['method_id'] for r in rr)
        class_counts = Counter(records[0]['class'] for records in grouped.values())
        output['cohorts'][dataset] = {'rows': len(rr), 'cases': len(grouped),
            'method_counts': dict(method_counts), 'class_counts': dict(class_counts),
            'within_pair_manifest_mismatches': differences,
            'duplicate_method_case_keys': len(rr)-len({(r['method_id'],r['case_id']) for r in rr}),
            'failure_rows': sum(int(r['failure']) for r in rr),
            'nonfinite_primary_metrics': sum(not math.isfinite(float(r[key])) for r in rr for key in ('angle_rmse_deg','capacity_share_rms_Nm','tau_peak_Nm'))}
    means = {}
    for dataset, rr in data.items():
        methods = sorted({r['method_id'] for r in rr})
        means[dataset] = {m:{k:st.fmean(float(r[k]) for r in rr if r['method_id']==m)
            for k in ('angle_rmse_deg','capacity_share_rms_Nm','tau_peak_Nm')} for m in methods}
    output['means'] = means
    output['paired_checks'] = []
    for dataset in ('N200','PI40','pureFF40'):
        indexed = {(r['case_id'],r['method_id']):r for r in data[dataset]}
        for row_number, record in enumerate(rows(dataset,'paired_comparisons.csv'), 2):
            if record['cohort'] != 'all_outcomes_finite_pairs': continue
            a=record.get('methodA',record.get('dynamicMethod'))
            b=record.get('methodB',record.get('comparatorMethod'))
            metric=record['metric']
            differences=[float(indexed[(case,a)][metric])-float(indexed[(case,b)][metric])
                for case in sorted({r['case_id'] for r in data[dataset]})]
            calculated=st.fmean(differences)
            output['paired_checks'].append({'dataset':dataset,'csv_row':row_number,'a':a,'b':b,'metric':metric,
                'n':len(differences),'computed_mean':calculated,'saved_mean':float(record['meanDifference']),
                'absolute_residual':abs(calculated-float(record['meanDifference'])),
                'worse':sum(v>0 for v in differences),'better':sum(v<0 for v in differences),'ties':sum(v==0 for v in differences),
                'saved_ci':[float(record['ciLower95']),float(record['ciUpper95'])]})
    dyn='dynamic_capacity_ladrc'; static='static_capacity_ladrc'; master='master_capacity_pi'
    n200=means['N200']
    output['percentages']={
        'share_reduction_percent':100*(n200[static]['capacity_share_rms_Nm']-n200[dyn]['capacity_share_rms_Nm'])/n200[static]['capacity_share_rms_Nm'],
        'angle_reduction_vs_master_percent':100*(n200[master]['angle_rmse_deg']-n200[dyn]['angle_rmse_deg'])/n200[master]['angle_rmse_deg'],
        'peak_mean_increase_vs_master_percent':100*(n200[dyn]['tau_peak_Nm']-n200[master]['tau_peak_Nm'])/n200[master]['tau_peak_Nm']}
    classes={r['case_id']:r['class'] for r in manifests['N200']}
    output['four_class_values']={}
    for c in ('1','2','3','4'):
        output['four_class_values'][c]={m:{k:st.fmean(float(r[k]) for r in data['N200'] if r['method_id']==m and classes[r['case_id']]==c)
            for k in ('angle_rmse_deg','capacity_share_rms_Nm')} for m in (static,dyn)}
    output['table6_source_values']={}
    for method in n200:
        rr=[r for r in data['N200'] if r['method_id']==method]
        timing=[(i+2,r) for i,r in enumerate(data['N200']) if r['method_id']==method and math.isfinite(float(r['solver_p95_ms']))]
        top=max(timing,key=lambda x:float(x[1]['solver_p95_ms'])) if timing else None
        output['table6_source_values'][method]={
            'instant_max_A':max(float(r['true_current_excess_peak_A']) for r in rr),
            'outside_window_max_A':max(float(r['true_current_excess_after_grace_A']) for r in rr),
            'excess_integral_mean_A_s':st.fmean(float(r['excess_integral_A_s']) for r in rr),
            'solver_p95_max_ms':float(top[1]['solver_p95_ms']) if top else None,
            'solver_max_case':top[1]['case_id'] if top else None,'solver_max_csv_row':top[0] if top else None}
    output['observer_mean_Nm']=st.fmean(float(r['observer_rmse_Nm']) for r in data['N200'] if r['method_id']==dyn)
    output['timing_contradiction']={'manuscript':{'dynamic':.919,'static':.998},
        'provided_N200_csv':{'dynamic':output['table6_source_values'][dyn]['solver_p95_max_ms'],
                             'static':output['table6_source_values'][static]['solver_p95_max_ms']}}
    output['split_checks']={}
    for dataset in ('PI40','PI_low_grid','pureFF40'):
        seeds=rows(dataset,'frozen_seed_manifest.csv'); splits=defaultdict(set); sensor=defaultdict(set)
        for r in seeds: splits[r['split']].add(r['sample_seed']); sensor[r['split']].add(r['sensor_seed'])
        names=sorted(splits)
        output['split_checks'][dataset]={'counts':{n:len(splits[n]) for n in names},
            'sample_seed_intersections':{f'{a}|{b}':sorted(splits[a]&splits[b]) for i,a in enumerate(names) for b in names[i+1:]},
            'sensor_seed_intersections':{f'{a}|{b}':sorted(sensor[a]&sensor[b]) for i,a in enumerate(names) for b in names[i+1:]}}
    output['between_primary_test_seed_overlap']={}
    primary=('N200','PI40','pureFF40')
    for i,a in enumerate(primary):
        for b in primary[i+1:]:
            output['between_primary_test_seed_overlap'][f'{a}|{b}']=sorted({r['sample_seed'] for r in manifests[a]}&{r['sample_seed'] for r in manifests[b]})
    output['training_checks']={}
    for dataset in ('PI40','PI_low_grid'):
        training=rows(dataset,'training.csv'); grid=rows(dataset,'candidate_grid.csv')
        block_means=[st.fmean(float(r['cost']) for r in training[i:i+4]) for i in range(0,len(training),4)]
        reconstructed_costs=[float(r['angle_rmse_deg'])/.1+.2*float(r['capacity_share_rms_Nm'])/2000+.05*float(r['tau_peak_Nm'])/80000+100*int(r['failure']) for r in training]
        output['training_checks'][dataset]={'rows':len(training),'candidate_count':len(grid),
            'selection':rows(dataset,'selection.csv'),'four_row_block_mean_costs':block_means,
            'failure_count':sum(int(r['failure']) for r in training),
            'max_cost_identity_residual':max(abs(a-float(b['cost'])) for a,b in zip(reconstructed_costs,training))}
    ff={(r['case_id'],r['method_id']):r for r in data['pureFF40']}
    zero='observer_torque_pi_v2_ext'; feed='capacity_feedforward_v3'
    classff={r['case_id']:r['class'] for r in manifests['pureFF40']}
    tied=[case for case in classff if float(ff[(case,zero)]['capacity_share_rms_Nm'])==float(ff[(case,feed)]['capacity_share_rms_Nm'])]
    output['pureFF_zero_ties']={'count':len(tied),'class_counts':dict(Counter(classff[c] for c in tied)),
                               'non_normal_ties':[c for c in tied if classff[c]!='1']}
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main', 'm':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
    with ZipFile(P/'manuscript.docx') as archive: xml=etree.fromstring(archive.read('word/document.xml'))
    paragraphs=xml.xpath('./w:body/w:p',namespaces=ns)
    citations=[]
    for i,paragraph in enumerate(paragraphs,1):
        if i>=182:continue
        for run in paragraph.xpath('.//w:r',namespaces=ns):
            text=''.join(run.xpath('./w:t/text()',namespaces=ns))
            if re.fullmatch(r'\[\d+(?:[,，]\d+)*\]',text):
                citations.append({'p':i,'text':text,'red':run.xpath('./w:rPr/w:color/@w:val',namespaces=ns),
                                  'vert':run.xpath('./w:rPr/w:vertAlign/@w:val',namespaces=ns)})
    output['document_integrity']={'paragraphs':len(paragraphs),'native_math_count':len(xml.xpath('.//m:oMath',namespaces=ns)),
        'tables':len(xml.xpath('./w:body/w:tbl',namespaces=ns)),'images':len(xml.xpath('.//*[local-name()="drawing"]')),
        'citations':citations,'sections':len(xml.xpath('.//w:sectPr',namespaces=ns)),
        'forbidden_marker_count':''.join(xml.xpath('.//w:t/text()',namespaces=ns)).count('【需作者核对原文】')}
    (ROOT/'audit'/'checked_values.json').write_text(json.dumps(output,ensure_ascii=False,indent=2),encoding='utf-8')
    keys=('percentages','observer_mean_Nm','timing_contradiction','split_checks','between_primary_test_seed_overlap','pureFF_zero_ties')
    print(json.dumps({k:output[k] for k in keys},ensure_ascii=False,indent=2))
    print('max_saved_delta_residual',max(r['absolute_residual'] for r in output['paired_checks']))
    print('document_summary',{k:v for k,v in output['document_integrity'].items() if k!='citations'})
    print('citation_count',len(citations),'all_red',all(r['red']==['FF0000'] for r in citations))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
