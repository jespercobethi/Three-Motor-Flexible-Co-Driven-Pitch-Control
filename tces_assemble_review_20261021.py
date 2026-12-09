from __future__ import annotations
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版/闭环稿独立审阅_20261020')
PACKET=ROOT/'packet'
OUT=ROOT/'release'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    frozen=json.loads((OUT/'individual_reports_frozen.json').read_text(encoding='utf-8'))
    parts=[]
    for n in (1,2,3):
        folder=ROOT/'reports'/f'R{n}'
        marker=json.loads((folder/'FINALIZED.json').read_text(encoding='utf-8'))
        md=folder/f'Reviewer_{n}.md';js=folder/f'Reviewer_{n}.json'
        assert sha(md)==marker['report_md_sha256']
        assert sha(js)==marker['report_json_sha256']
        parts.append(md.read_text(encoding='utf-8').strip())
    synthesis=ROOT/'synthesis'/'Synthesis.md'
    synjson=ROOT/'synthesis'/'Synthesis.json'
    synmarker=json.loads((ROOT/'synthesis'/'FINALIZED.json').read_text(encoding='utf-8'))
    assert sha(synthesis)==synmarker.get('report_md_sha256',synmarker.get('synthesis_md_sha256'))
    assert sha(synjson)==synmarker.get('report_json_sha256',synmarker.get('synthesis_json_sha256'))
    sy=json.loads(synjson.read_text(encoding='utf-8'))
    assert sy['packet_sha256']==frozen['packet_sha256']
    audits=json.loads((ROOT/'audit'/'forensic_audit.json').read_text(encoding='utf-8'))
    origin=Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版/正文恢复稿闭环修正_20261020/三电机共驱叶片变桨协调控制仿真研究_电工技术学报_闭环文字修正稿_20261020.docx')
    assert sha(origin)=='15362ebaccf4d56086556bdf3206c43ecdd7085111aa72d82c14b749a3c4a5f7'
    setup='''# 《电工技术学报》闭环稿模拟审阅

2026年10月21日。三份互盲独立审阅和一份后置综合评估。

## Review setup

**Input scope**  最新《三电机共驱叶片变桨协调控制仿真研究》闭环文字修正稿。原生Word及10页Word导出PDF，210个正文段落、20个编号公式、6图、6表。

**Assessment boundary**  模拟同行评审。目标为《电工技术学报》，Nature五轴只用于组织评估，不代表该专业期刊的录用门槛。本轮只审阅，未改写论文，未运行新仿真、MATLAB或bootstrap，也未独立重现全部轨迹。

**Shared manuscript claim summary**  在假设机电模型与设定工况内，角动量差重构、30 ms柔性传动终点预测及受约束QP的组合分配，相对同外环静态和无积分纯前馈，减小实际支路转矩相对上报能力比例的动态偏差。角度差区间跨零，未作等效检验。

**Visible evidence base**  三个隔离上下文收到相同650文件不可变材料包，各自仅增加预定侧重点。包内包含当前稿件及图表、既有实验CSV、协议、冻结配置与MATLAB文本源码，以及2026年10月20日本地保存的期刊官网说明和作者给定模板。材料包清单SHA256为`23d2ce4c2713b8d5b4c982ee81a4b8b869df90b8c3f825a58d4199a431a9c3af`。

**Missing materials affecting confidence**  本包不含全部大体积轨迹MAT或被引文献全文。计时来源与环境记录的缺口另见AUD-06和AUD-08。既有CSV的算术对应不等同于独立重现全部计算。

**Independence and sequence**  三报告的侧重点事先固定为技术有效性、原创性与科学重要性、跨领域读者与可读性。各报告分别定稿和锁定，之后才进行数字一致性核查及第四个独立上下文中的综合评估。报告原文保留，未因重复意见或后置发现而重写。

**Reading guide**  下列三份报告为冻结原文，综合评估在其后。完整核查记录与逐项数值另存，当前稿件原文件保持不变。
'''
    links='\n\n'.join([
        f'[审阅后的逐项一致性核查](<{(ROOT/"audit"/"forensic_audit.md").as_posix()}>)',
        f'[可追溯的重算数值](<{(ROOT/"audit"/"checked_values.json").as_posix()}>)',
        f'[2026年10月20日保存的期刊投稿指南](<{(PACKET/"journal"/"tces_submission.html.txt").as_posix()}>)'])
    full=setup+'\n'+links+'\n\n'+'\n\n'.join(parts)+'\n\n'+synthesis.read_text(encoding='utf-8').strip()+'\n'
    target=OUT/'电工技术学报_闭环稿_三份独立审阅与综合评估_20261021.md'
    target.write_text(full,encoding='utf-8')
    for n in (1,2,3):
        assert full.count(f'# Reviewer {n}\n')==1
    assert full.count('# Cross-review synthesis (post-review; not shown to reviewers)')==1
    ids=set()
    for n in (1,2,3):
        j=json.loads((ROOT/'reports'/f'R{n}'/f'Reviewer_{n}.json').read_text(encoding='utf-8'))
        ids.update(c['id'] for c in j['major_concerns']+j['minor_comments'])
        assert 'Major Concerns' in parts[n-1] and 'Minor Comments' in parts[n-1]
        assert not re.search(r'(agree with|as Reviewer [123] noted|另一[位份]审稿|其他审稿人)',parts[n-1],re.I)
    referenced=set(re.findall(r'R[123]-[Mm]\d+',synthesis.read_text(encoding='utf-8')))
    assert referenced<=ids, ('Unknown concern references',referenced-ids)
    qa={'released_UTC':datetime.now(timezone.utc).isoformat(),'reviewer_count':3,'synthesis_count':1,
        'independent_contexts':True,'packet_sha256':frozen['packet_sha256'],
        'source_manuscript_unchanged':True,'source_sha256':sha(origin),
        'report_sha256':sha(target),'output':str(target),'reviewer_concern_ids':sorted(ids),
        'synthesis_references_valid':True,'audit_status_counts':audits['status_counts'],
        'no_new_simulation_or_bootstrap':True}
    (OUT/'delivery_QA.json').write_text(json.dumps(qa,ensure_ascii=False,indent=2),encoding='utf-8')
    scripts=ROOT/'scripts';scripts.mkdir(exist_ok=True)
    for name in ('tces_review_release_20261021.py','tces_audit_facts_20261021.py','tces_audit_checks_20261021.py','tces_write_audit_20261021.py','tces_assemble_review_20261021.py'):
        src=Path(__file__).parent/name
        shutil.copy2(src,scripts/name)
    print(json.dumps(qa,ensure_ascii=False,indent=2))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
