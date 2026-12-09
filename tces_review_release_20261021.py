from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版/闭环稿独立审阅_20261020')
PACKET = ROOT / 'packet'
EXPECTED_PACKET = '23d2ce4c2713b8d5b4c982ee81a4b8b869df90b8c3f825a58d4199a431a9c3af'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_packet() -> dict:
    manifest_path = PACKET / 'manifest.json'
    assert sha(manifest_path) == EXPECTED_PACKET, 'Packet manifest changed'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    failures = []
    for item in manifest['files']:
        path = PACKET / item['path']
        if not path.is_file() or path.stat().st_size != item['bytes'] or sha(path) != item['sha256']:
            failures.append(item['path'])
    assert not failures, failures
    return {'packet_sha256': EXPECTED_PACKET, 'files_verified': len(manifest['files'])}


def freeze_reports() -> dict:
    checks = verify_packet()
    reports = []
    for n in (1, 2, 3):
        folder = ROOT / 'reports' / f'R{n}'
        md = folder / f'Reviewer_{n}.md'
        js = folder / f'Reviewer_{n}.json'
        marker = folder / 'FINALIZED.json'
        assert all(p.is_file() for p in (md, js, marker)), f'R{n} incomplete'
        finalized = json.loads(marker.read_text(encoding='utf-8'))
        report = json.loads(js.read_text(encoding='utf-8'))
        assert finalized['packet_sha256'] == EXPECTED_PACKET
        assert report['packet_sha256'] == EXPECTED_PACKET
        assert sha(md) == finalized['report_md_sha256']
        assert sha(js) == finalized['report_json_sha256']
        required = ['reviewer_id', 'emphasis', 'overall_assessment', 'interested_readers',
                    'strengths', 'five_axes', 'recommendation_posture', 'major_concerns',
                    'minor_comments', 'risk_unsupported_claims', 'coverage_12_axes', 'files_consulted']
        assert not [key for key in required if key not in report]
        assert len(report['five_axes']) == 5, f'R{n} five-axis coverage incomplete'
        for item in report['major_concerns']:
            assert isinstance(item['blocking'], bool)
            assert item['id'].startswith(f'R{n}-M')
            for key in ('claim_pointer', 'evidence_pointer', 'resolution_test'):
                assert item.get(key), f'{item["id"]} missing {key}'
        for item in report['minor_comments']:
            assert item['id'].startswith(f'R{n}-m')
            assert item.get('evidence_pointer')
        for path in (md, js, marker):
            path.chmod(0o444)
        reports.append({'reviewer': n, 'md': str(md), 'json': str(js), **finalized})
    out = ROOT / 'release'
    out.mkdir(exist_ok=True)
    result = {**checks, 'all_reports_frozen_UTC': datetime.now(timezone.utc).isoformat(),
              'reports': reports, 'audit_must_start_after_this_record': True}
    target = out / 'individual_reports_frozen.json'
    if target.exists():
        previous = json.loads(target.read_text(encoding='utf-8'))
        assert previous['reports'] == reports, 'Frozen reports changed'
        return previous
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    target.chmod(0o444)
    return result


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['verify-packet', 'freeze-reports'])
    args = parser.parse_args()
    result = verify_packet() if args.command == 'verify-packet' else freeze_reports()
    print(json.dumps(result, ensure_ascii=False, indent=2))
