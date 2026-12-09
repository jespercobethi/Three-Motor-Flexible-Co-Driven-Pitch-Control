"""Package the two text revisions and the frozen 3+1 review record.

Does not edit manuscript content or execute any experiment.
"""
from pathlib import Path
import hashlib, json, re, shutil, sys, zipfile
from lxml import etree
from docx import Document
from precise_round2_inventory import ROOT, NS, xp, stream

sys.stdout.reconfigure(encoding='utf8')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def canonical(nodes):
    return [etree.tostring(n, method='c14n') for n in nodes]


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf8')


def preserve_records():
    dest = ROOT / '既有PI整定记录_20261020'
    dest.mkdir(exist_ok=True)
    records = []
    locations = {
        'phase94': Path('D:/Three motors journal/results/s6_observer_pi_full_20261008_171009_307'),
        'phase95': Path('D:/Three motors journal/results/s95_pi_lowerbound_full_20261008_174230_216'),
    }
    for batch, source in locations.items():
        out = dest / batch
        out.mkdir(exist_ok=True)
        for name in ('training.csv', 'frozen_seed_manifest.csv', 'candidate_grid.csv',
                     'selection.csv', 'metadata.json', f'{batch}_protocol.md'):
            src = source / name
            if not src.exists():
                continue
            target = out / name
            shutil.copy2(src, target)
            assert sha(src) == sha(target)
            records.append({'batch': batch, 'source': str(src),
                            'copy': str(target.relative_to(ROOT)), 'sha256': sha(src),
                            'bytes': src.stat().st_size})
        snapshot = source / 'source_snapshot.zip'
        with zipfile.ZipFile(snapshot) as z:
            matches = [n for n in z.namelist() if n.replace('\\', '/').endswith(f'/run_{batch}.m')
                       or n == f'run_{batch}.m']
            assert len(matches) == 1, (batch, matches)
            member = matches[0]
            payload = z.read(member)
            target = out / f'run_{batch}.m'
            target.write_bytes(payload)
            records.append({'batch': batch, 'source': str(snapshot), 'zip_member': member,
                            'source_zip_sha256': sha(snapshot),
                            'copy': str(target.relative_to(ROOT)), 'sha256': sha(target),
                            'bytes': len(payload)})
    dump(dest / '来源与哈希.json', records)
    (dest / '说明.md').write_text('''# 既有PI整定记录

本目录只复制冻结的既有训练结果、种子清单、候选网格、选中参数和对应训练入口，没有运行新仿真、参数再整定或bootstrap。

phase94使用941101至941104四组训练样本，phase95使用951101至951104，二者不是同一训练批次。两网格仅共享Kp=0.05、Ki=3 s⁻¹一个候选。两个批内最优得分约为0.605079和1.098851，不能直接比较为同样本下的网格最小值。

独立编辑审计从96行既有训练结果重建了两批各12个候选的式(19)平均代价，残差小于4.7×10⁻¹³，分别对应批内选中参数0.05/3与0/0。完整算术记录见交付包内 forensic_audit_20261020.json 的 pi_full_candidate_recomputation_and_provenance。该复核仅解释训练选择记录，不证明零增益反馈最优性的普遍结论。

这些记录没有补出相对重构误差Dρe和30 ms预测窗传播统计，也没有独立复算主实验的配对置信区间或确认计时批次。原论文中相关作者待补标记仍保留。
''', encoding='utf8')
    return dest


def verify_final():
    inv = json.loads((ROOT / 'input_inventory.json').read_text(encoding='utf8'))
    production = json.loads((ROOT / 'post_review_production_changes_20261020.json').read_text(encoding='utf8'))
    results = []
    for entry in production:
        code = entry['code']
        source = Path(inv[code]['source'])
        final = Path(entry['final_docx'])
        assert sha(source) == inv[code]['sha256'], 'Source was modified'
        assert sha(final) == entry['final_docx_sha256'], 'Final changed after production verification'
        a, b = Document(source), Document(final)
        ax, bx = a._element, b._element
        protected = {}
        for expr in ('.//m:oMath', './/w:drawing', './/w:tbl', './/w:sectPr', './/w:pPr', './/w:object'):
            protected[expr] = canonical(xp(ax, expr)) == canonical(xp(bx, expr))
        assert all(protected.values())
        with zipfile.ZipFile(source) as za, zipfile.ZipFile(final) as zb:
            assert set(za.namelist()) == set(zb.namelist())
            assert zb.testzip() is None
            changed = [n for n in za.namelist() if za.read(n) != zb.read(n)]
            assert changed == ['word/document.xml'], changed
            for member in zb.namelist():
                if member.endswith(('.xml', '.rels')):
                    etree.fromstring(zb.read(member))
        old_tasks = re.findall(r'【[^】]*(?:待作者|作者待)[^】]*】', '\n'.join(p.text for p in a.paragraphs))
        new_tasks = re.findall(r'【[^】]*(?:待作者|作者待)[^】]*】', '\n'.join(p.text for p in b.paragraphs))
        assert old_tasks == new_tasks
        edited = []
        for idx, (pa, pb) in enumerate(zip(a.paragraphs, b.paragraphs), 1):
            if stream(pa)[0] != stream(pb)[0]:
                edited.append(idx)
        qa = json.loads((ROOT / f'qa_{code}_final' / 'render_report.json').read_text(encoding='utf8'))
        result = {'journal': entry['journal'], 'code': code, 'source': str(source),
                  'source_sha256': sha(source), 'final_docx': str(final),
                  'final_docx_sha256': sha(final), 'changed_package_parts': changed,
                  'protected_xml': protected, 'OMML_count': len(xp(bx, './/m:oMath')),
                  'drawing_count': len(xp(bx, './/w:drawing')), 'table_count': len(b.tables),
                  'paragraph_count_unchanged': len(a.paragraphs) == len(b.paragraphs),
                  'changed_paragraphs_from_source': edited,
                  'author_task_markers_retained': old_tasks,
                  'all_body_citations_red_super_TNR': all(c['red'] and c['times_new_roman'] and c['superscript'] for c in entry['citations']),
                  'actual_PDF_render': qa,
                  'validation_scope': 'ZIP integrity, XML parse, python-docx open, canonical protection comparison; not full ECMA schema certification'}
        results.append(result)
    dump(ROOT / '最终保护校验_20261020.json', results)
    return results


def combine_reports(results):
    manifests = json.loads((ROOT / 'reviews' / 'frozen_reports_manifest.json').read_text(encoding='utf8'))
    for entry in manifests:
        for kind in ('md', 'json'):
            assert sha(entry[kind]) == entry[f'{kind}_sha256'], 'Frozen review was altered'
    paths = []
    for item in results:
        code, journal = item['code'], item['journal']
        frozen = ROOT / 'packets' / code / 'manuscript.docx'
        sections = [f'''# 《{journal}》三份独立审阅与综合评估

## Review setup

本报告使用 nature-reviewer 技能。三份评审分别在互相隔离的上下文中完成，获得同一不可变稿件包、相同本刊资料及预先分配的阅读重点。完成后冻结文件，再另行开展独立编辑审计和综合，不向评审回传意见。本文不虚构评审人身份，不代表期刊真实决定。

评审对象为20261019文字修订快照。其SHA-256为 `{sha(frozen)}`。评审包含全文、Word导出预览、图表及可见的冻结控制代码和选参记录，缺完整测试逐组指标、相对重构误差和完整预测传播诊断。期刊要求来自本任务 journal_sources 中的官网存档。

三位报告在下文逐份原文收录，重复和分歧均保留。20261020交付版在审后另作四处局部措辞校正和新增中文字体继承修复，未宣称评审已复审交付版。变更及审计结果单列于综合。

领域评价使用原创性、科学意义、技术可靠性、跨方向可读性和叙述质量五轴，并依本刊电机驱动与控制读者校准，不以Nature的综合学科选稿门槛替代本刊要求。
''']
        for number in (1, 2, 3):
            content = (ROOT / 'reviews' / code / f'R{number}.md').read_text(encoding='utf8')
            sections.append(f'\n\n---\n\n## Reviewer {number} 原冻结报告\n\n' + content)
        sections.append('\n\n---\n\n## Cross-review synthesis\n\n' + (ROOT / f'synthesis_{code}_20261020.md').read_text(encoding='utf8'))
        sections.append('''

## 交付版视觉检查补记

两刊20261020交付版均已由本机Word 2016只读导出PDF，并逐页检查实际渲染。修改保持原有分栏、段落属性、图片尺寸及表格结构。文字扩充会自然重排分页，因此未把“结构保留”解释为页数或每页留白不变。末页存在较大留白；电工电能新技术稿式(10)与式号跨栏的问题仍列为排版待改项。本轮未用改变段距、字号、图表尺寸或分栏的方法挤页，以遵守仅修改对应文字的约束。详细结果见各qa目录的 visual_qa_20261020.md。

作者待补标记按此前要求原样保留，不能当作完成的实验或可直接投稿的正文。旧标记中的“表7”实际对应当前表6，已在修改对照和综合评估中标明，未冒称该原串已修复。
''')
        out = ROOT / f'{journal}_三份独立审阅与综合评估_20261020.md'
        out.write_text('\n'.join(sections), encoding='utf8')
        paths.append(out)
    return paths


def write_ledger(results):
    text = '''# 六项修改对照与保护校验

## 交付范围

同步修订《电工电能新技术》《电气传动》两个版本。文件名为20261020六项意见文字修订稿，不将仍含作者待补项的文件标成可直接投稿终稿。

源稿是五千字紧凑单栏图表稿在本次执行时的实际文件，以 input_inventory.json 中哈希为准。此前另存的旧版本和本轮不可变评审快照均未覆盖。

## 六项落实

| 用户要求 | 当前版本的实际处理 |
| --- | --- |
| 摘要末句 | 用相对上报能力比例的实际支路动态偏差描述收益，消除非等容量下“均衡”的歧义；保留当前稿角度配对区间跨零、未建立等效性及仿真假设边界，不恢复旧稿“精度基本相当”的超额解释。 |
| 2.5稳定条件 | 明确0<ωoΔ<2、ωc>0及kβ>0分别对应名义离散观测器与连续理想运动外环，未扩张为完整柔性闭环稳定证明。原数学对象保持。 |
| 3.1基准定义与网格 | 用户已明确选择保留冻结结构和参数。均衡PI仍使用名义弹性/阻尼估计，增益0.15、0.6；直接转矩PI保留实际初始网格{0.05,0.15,0.3,0.6}×{3,9,27}及随后低增益网格。补充结构说明，不套用与冻结记录冲突的旧替换文本。 |
| 图5图注与图6图题 | 图5新增支路1/2/3黑、深灰、浅灰及目标线重合说明，并保留子图(a)(b)(c)文字解释。图6中文题名缩短，沿用当前“重载”术语。图片本身、大小、位置属性未改。 |
| 计时表注 | 当前压缩稿计时表已编号为表6，在实际表6下注明MATLAB R2021b、三变量QP核心段与回退判断、轨迹内P95再跨200条取最大值，以及未独立采集代数投影计时。未改表格、数值或旧作者标记。 |
| 讨论深化 | 明确组合机制整体收益与逐项消融边界、30 ms预测及峰值折中；保留有依据的既有工作区别；Dρρ=0仅消去沿上报比例向量的误差，未把任意共模误差都视为可抵消。5.2保留原五个内嵌公式，新增相对误差及预测传播仍待实证诊断的解释。 |

## 审后四处局部校正

三位评审冻结后，独立编辑审计及代码核对发现三处需改准的措辞，并查明PI批次来源。另开20261020版本处理，不回改原独立报告。

1. 主从PI保存的是前周期主轴投影前转矩指令，不是分配比例。
2. 式(8)约束描述改为目标速度范围，避免误读为有斜率限制状态的瞬时范围。
3. “失败取无穷大”限定为数值计算失败；有限物理越限仍由式(19)罚项计分。
4. 两轮PI训练批次不同。说明第二批四样本及其候选集合边界，禁止把跨批得分比较当作同数据扩大网格的单调性结论。

新增中文中两处从变量样式继承的斜体/粗体已恢复为正文样式。保留西文变量格式、中文宋体、西文与数字Times New Roman以及红色上标引文。

## 格式保护与实际预览

逐一对比源稿和最终稿的XML。每稿247个m:oMath、六幅图、六个表格及全部段落属性、分节属性均保持。ZIP内仅word/document.xml有变化，其余部件原字节复制。所有正文文献标引均为红色、上标和Times New Roman。Word 2016只读打开并导出预览，没有保存回源稿。

本轮只修改对应文字，未重排图片、修改分栏或挤压字号。实际PDF两刊均10页，末页有较大留白；电工电能新技术稿式(10)式号与主体仍存在跨栏分离。这些版面问题已列为待改，未声称本轮完成低留白排版。若下一轮允许修改段落分页/留白，可单独处理。

上述校验是ZIP/XML完整性、可打开性和保护对象一致性检查，不等于完整ECMA模式认证或数学推导/仿真再验证。

## 审阅与未决项

两刊分别完成三份独立审阅和一份综合评估，共六份原始报告及两份综合。报告原文件冻结，独立一致性审计与后续文字修正单列。综合建议均为大修后再评估；这不是编辑部意见或录用概率。

优先待补为相对重构误差Dρe及30 ms传播诊断、主实验逐配对可复算材料、计时批次和硬件环境追溯，以及近期文献的可核查定位。既有PI训练记录已整理，解释批内选参，不代替这些缺失分析。没有运行新仿真、再整定或bootstrap，没有补造结果。

原稿六处作者待补/待核对标记原样保留，其中旧“表7”实际对应当前表6。相关E1/E4不视为已完成，E2/E3不强行新增为全部必做实验。作者出生年“2002—”未被证明是占位，不据此改个人资料。电气传动官网存档要求MathType，当前保留的OMML公式制作兼容性仍需按实际投稿模板处理，本轮没有转换公式。

## 文件索引

- 最终论文为本目录两份 *_六项意见文字修订稿_20261020.docx。
- 完整审阅汇编为两份 *_三份独立审阅与综合评估_20261020.md。
- reviews 中为六份原始独立MD/JSON与冻结哈希。
- forensic_audit_20261020.md/.json 为单独编辑审计。
- 既有PI整定记录_20261020 为已有数据的只读副本与来源哈希。
- 最终保护校验_20261020.json 记录最终稿和输入哈希、保护XML及渲染计数。
- post_review_production_changes_20261020.json 单列四处审后文字修改及字体修正。
'''
    out = ROOT / '六项修改对照与保护校验_20261020.md'
    out.write_text(text, encoding='utf8')
    return out


def package(results, evidence, reports, ledger):
    members = {}

    def add(path, name=None):
        path = Path(path)
        if path.is_file():
            members[name or path.relative_to(ROOT).as_posix()] = path

    for result in results:
        add(result['final_docx'])
        add(result['source'], 'source_inputs/' + Path(result['source']).name)
    for p in reports + [ledger]:
        add(p)
    for folder in ('reviews', '既有PI整定记录_20261020', 'journal_sources'):
        for p in (ROOT / folder).rglob('*'):
            add(p)
    for name in ('forensic_audit_20261020.md', 'forensic_audit_20261020.json',
                 'post_review_production_changes_20261020.json', '最终保护校验_20261020.json',
                 'ateee_revision_verification.json', 'drive_revision_verification.json',
                 'reviewer_briefs.json', 'input_inventory.json',
                 'synthesis_ateee_20261020.md', 'synthesis_ateee_20261020.json',
                 'synthesis_drive_20261020.md', 'synthesis_drive_20261020.json'):
        add(ROOT / name)
    # Include the frozen packets and source anchors except large render/PDF previews.
    for p in (ROOT / 'packets').rglob('*'):
        if p.is_file() and p.suffix.lower() not in ('.png', '.pdf'):
            add(p)
    for code in ('ateee', 'drive'):
        add(ROOT / f'qa_{code}_final' / 'visual_qa_20261020.md')
        add(ROOT / f'qa_{code}_final' / 'render_report.json')
        add(ROOT / f'qa_{code}_final' / 'word_export.json')
    for p in Path(__file__).parent.glob('precise_round2_*.py'):
        add(p, 'scripts/' + p.name)
    # Formatter dependency used by the user's Python workflow.
    helper = ROOT.parent / '分阶段方案修订_20261019' / 'apply_staged_revision.py'
    add(helper, 'scripts/formatter_dependency/apply_staged_revision.py')
    readme = ROOT / '交付包说明_20261020.md'
    readme.write_text('''# 两刊文字修订与独立审阅交付包

先阅读“六项修改对照与保护校验_20261020.md”，两份20261020 DOCX为本轮文字修订交付稿。两份“独立审阅与综合评估”汇编均完整包含三份冻结报告及审后综合。

source_inputs保留本轮输入快照，packets中保留20261019审阅快照及文字来源，reviews中保留六份冻结MD/JSON。审阅、审计、交付稿是不同阶段，不能把审后文字修订描述为三位评审已复审。

压缩包不收录PDF和PNG预览，以免把内部视觉QA图混作论文交付内容。完整原始packet及Word导出预览仍保留在本机任务根目录，原packet manifest中列出的PDF/PNG可在那里核对。DOCX内原六幅图片均完整保留。交付清单只列本压缩包实际收录文件，不冒称精简后的packet目录包含原packet全部成员。

scripts中为实际Python工作脚本及格式化依赖。脚本保留本机绝对路径以便追溯，先核对路径和输入哈希；不要无意覆盖已交付稿。源码包含绝对路径依赖，不宣称解压后在任意机器上直接可运行。

既有PI记录仅复制已有训练结果，没有执行新仿真或统计重采样。论文中的作者待补标记及已知版面问题仍存在，详见修改对照与各刊综合，当前交付并非可直接投稿的最终无待办版本。
''', encoding='utf8')
    add(readme)
    manifest = [{'file': n, 'sha256': sha(p), 'bytes': p.stat().st_size}
                for n, p in sorted(members.items())]
    dump(ROOT / '交付清单_20261020.json', manifest)
    add(ROOT / '交付清单_20261020.json')
    target = ROOT / '两刊文字修订与独立审阅_20261020.zip'
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, path in sorted(members.items()):
            z.write(path, name)
    with zipfile.ZipFile(target) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(members)
        for row in manifest:
            assert hashlib.sha256(z.read(row['file'])).hexdigest() == row['sha256']
    print(json.dumps({'zip': str(target), 'bytes': target.stat().st_size,
                      'members': len(members), 'reports': [str(p) for p in reports],
                      'word': [r['final_docx'] for r in results]}, ensure_ascii=False))


if __name__ == '__main__':
    evidence = preserve_records()
    results = verify_final()
    reports = combine_reports(results)
    ledger = write_ledger(results)
    # Full packaging waits for both final visual QA reports.
    if all((ROOT / f'qa_{c}_final' / 'visual_qa_20261020.md').exists() for c in ('ateee', 'drive')):
        package(results, evidence, reports, ledger)
    else:
        print('Reports, evidence and verification prepared. Visual QA pending; ZIP not yet built.')
