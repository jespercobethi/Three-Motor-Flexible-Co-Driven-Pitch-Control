"""Read-only deterministic audit of existing records, gated on three frozen reviews."""
from __future__ import annotations

import csv
import hashlib
import json
import math
import statistics
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版/闭环稿独立审阅_20261020')
PACKET = ROOT / 'packet'


def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def summarize(rows):
    if not rows:
        return {'rows': 0}
    fields = list(rows[0])
    method = next((k for k in fields if k.lower().replace('_', '') in ('method', 'methodid', 'methodname')), None)
    groups = defaultdict(list)
    for row in rows:
        groups[row[method] if method else 'all'].append(row)
    summaries = {}
    for label, group in groups.items():
        numeric = {}
        categories = {}
        for key in fields:
            values = [number(row[key]) for row in group]
            finite = [v for v in values if v is not None]
            if len(finite) == len(group):
                numeric[key] = {'n': len(finite), 'mean': statistics.fmean(finite),
                                'min': min(finite), 'max': max(finite),
                                'sd': statistics.stdev(finite) if len(finite) > 1 else 0}
            else:
                unique = sorted(set(str(row[key]) for row in group))
                if len(unique) <= 24:
                    categories[key] = unique
        summaries[label] = {'rows': len(group), 'numeric': numeric, 'categories': categories}
    return {'rows': len(rows), 'columns': fields, 'method_column': method, 'groups': summaries}


def main():
    freeze = ROOT / 'release' / 'individual_reports_frozen.json'
    assert freeze.exists(), 'Audit cannot start before all reviews are frozen'
    frozen = json.loads(freeze.read_text(encoding='utf-8'))
    for report in frozen['reports']:
        assert hashlib.sha256(Path(report['md']).read_bytes()).hexdigest() == report['report_md_sha256']
        assert hashlib.sha256(Path(report['json']).read_bytes()).hexdigest() == report['report_json_sha256']
    started = datetime.now(timezone.utc).isoformat()
    result = {'audit_started_UTC': started, 'reviews_frozen_UTC': frozen['all_reports_frozen_UTC'],
              'packet_sha256': frozen['packet_sha256'], 'scope': 'existing CSV records only; no simulation or bootstrap',
              'datasets': {}}
    for dataset in ('N200', 'PI40', 'PI_low_grid', 'pureFF40'):
        directory = PACKET / 'experiments' / dataset
        item = {}
        for name in ('paired_metrics.csv', 'sample_manifest.csv', 'training.csv', 'candidate_grid.csv',
                     'selection.csv', 'validation.csv', 'frozen_seed_manifest.csv'):
            path = directory / name
            if path.exists():
                item[name] = summarize(read_csv(path))
        for name in ('method_summary.csv', 'paired_comparisons.csv'):
            path = directory / name
            if path.exists():
                item[name] = read_csv(path)
        result['datasets'][dataset] = item
    out = ROOT / 'audit'
    out.mkdir(exist_ok=True)
    (out / 'deterministic_facts.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'written': str(out / 'deterministic_facts.json'), 'started_UTC': started,
                      'datasets': list(result['datasets'])}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
