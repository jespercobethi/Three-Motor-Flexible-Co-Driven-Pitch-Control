from pathlib import Path, PurePosixPath
import csv
import hashlib
import json
import shutil
import zipfile
from datetime import datetime, timezone

PROJECT = Path(r'D:\Three motors journal')
DEST = Path(r'D:\三电机论文复现包_20261011')
WORK = Path(__file__).resolve().parent
AUTHORITY = PROJECT / 'results/s7_reproduce_20261008_122133_202'
provenance = []

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda: f.read(1024 * 1024), b''):
            h.update(b)
    return h.hexdigest()

def copy_file(src, rel, role):
    target = DEST / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise RuntimeError(f'Destination already exists: {target}')
    source_sha = sha(src)
    shutil.copy2(src, target)
    assert sha(target) == source_sha, str(target)
    provenance.append(dict(path=target.relative_to(DEST).as_posix(), source=str(src),
                           source_sha256=source_sha, role=role))

def copy_tree(src, rel, role):
    assert src.is_dir(), str(src)
    for file in sorted(src.rglob('*')):
        if file.is_file():
            copy_file(file, Path(rel) / file.relative_to(src), role)

def write(rel, content):
    p = DEST / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding='utf-8', newline='\n')

def write_json(rel, value):
    write(rel, json.dumps(value, ensure_ascii=False, indent=2) + '\n')

if DEST.exists():
    raise RuntimeError('Refusing to overwrite the independent package.')
DEST.mkdir()
copy_tree(AUTHORITY, 'evidence/authority_run', 'adopted_historical_s7_export')
copy_tree(PROJECT / 'paper/ars_rewrite_20261009', 'paper/manuscript', 'completed_manuscript_and_historical_qa')
copy_tree(PROJECT / 'docs/masters_plan_20261010', 'planning/masters_plan_20261010', 'candidate_masters_plan')
for name in ['s5_review_20260929_214704_711', 'capacity_stress_20260929_213700_481',
             's7_tests_20261008_115752_931']:
    copy_tree(PROJECT / 'results' / name, f'evidence/supporting/{name}', 'historical_supporting_evidence')
for f in sorted((PROJECT / 'docs').iterdir()):
    if f.is_file():
        copy_file(f, Path('docs/research') / f.name, 'historical_research_documentation')
for name in ['reviews', 'literature_sources', 'corrections_20261007']:
    copy_tree(PROJECT / 'docs' / name, f'docs/research/{name}', 'historical_audit_and_source_material')
for name in ['NEXT_CHAT_CONTEXT.md', 'HANDOFF.md', 'IMPLEMENTATION_STATUS.md',
             'PAPER_REWRITE_HANDOFF_20261008.md', 'DECISIONS.md', 'README.md']:
    f = PROJECT / name
    if f.is_file():
        copy_file(f, f'docs/original_project_state/{name}', 'original_state_before_packaging')

# Extract original bytes, with safe relative paths. No code patches or execution.
snapshot = AUTHORITY / 'source_snapshot.zip'
manifest = list(csv.DictReader((AUTHORITY / 'code_manifest.csv').open(encoding='utf-8-sig', newline='')))
end_manifest = list(csv.DictReader((AUTHORITY / 'code_at_completion/code_manifest.csv').open(encoding='utf-8-sig', newline='')))
assert manifest == end_manifest, 'Historical start/end source manifests differ.'
expected = {}
for row in manifest:
    normalized = row['path'].replace('\\', '/')
    prefix = str(PROJECT).replace('\\', '/') + '/'
    assert normalized.startswith(prefix), normalized
    expected[normalized[len(prefix):]] = row['sha256']
extraction_rows = []
with zipfile.ZipFile(snapshot) as z:
    assert z.testzip() is None, 'Source snapshot CRC failure.'
    for info in z.infolist():
        if info.is_dir():
            continue
        rel = PurePosixPath(info.filename)
        assert not rel.is_absolute() and '..' not in rel.parts and ':' not in info.filename
        data = z.read(info)
        digest = hashlib.sha256(data).hexdigest()
        assert info.filename in expected and digest == expected[info.filename], info.filename
        target = DEST / 'code/frozen' / Path(*rel.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        provenance.append(dict(path=target.relative_to(DEST).as_posix(),
            source=f'{snapshot}::{info.filename}', source_sha256=digest, role='unchanged_adopted_source_snapshot'))
        extraction_rows.append(dict(path=info.filename, sha256=digest))
assert len(extraction_rows) == len(expected) == 136
write_json('code/frozen_source_verification.json', {
    'snapshot_sha256': sha(snapshot), 'checked_members': len(extraction_rows),
    'start_end_manifests_identical': True, 'members': extraction_rows,
    'scope': 'Snapshot archive and its two current historical manifests only; not all original consumed inputs.'})

missing_names = ['s5r_20260930_165438_315', 's6_formal_20260930_172819_449',
    's6_observer_pi_full_20261001_124335_395', 's95_pi_lowerbound_full_20261002_141721_894',
    's96_pure_feedforward_full_20261007_175401_272']
missing = [dict(run_id=n, original_path=str(PROJECT / 'results' / n),
    present_at_packaging=(PROJECT / 'results' / n).exists()) for n in missing_names]
assert not any(x['present_at_packaging'] for x in missing)
write_json('MISSING_INPUTS.json', dict(checked_date='2026-10-11', missing_adopted_runs=missing,
    full_original_reproduction='BLOCKED_MISSING_INPUTS', csv_postprocessing='AVAILABLE_NOT_RUN_THIS_TURN',
    note='Existing later run IDs are different studies and have not been substituted. Two replay raw/config MATs survive, not all required original raw trajectories.'))
write('MISSING_INPUTS.md', '''# 原始输入缺失说明

2026-10-11核查，以下论文采用的旧目录在原工程中不存在：

''' + '\n'.join(f'- `results/{n}`' for n in missing_names) + '''

它们原本保存冻结选参、paired_configs/jobs、1000条主阶段与每个补充阶段120条原子任务记录、样本/源码清单及轨迹。完整 `run_reproduce('paper')` 会重新读取这些原MAT、比较结果并重测8条轨迹；本包不能用导出的CSV伪造这些输入。即使关闭DoReplay，仍需要原始任务与轨迹，不能因此跳过来源审查。

包内保留四阶段逐样本CSV、统计MAT、历史日志、来源清单、全部136个冻结MATLAB程序以及两条历史6秒重放的raw/config/check MAT。两条保存的重放不等于1000条原始记录或8条被重测的原轨迹。保存MAT只做字节校验，本次没有重新加载、重放或验证其计算内容。

四组CSV可用于统计层重建。新入口只读取这些CSV及保存的配对身份，显式调用旧统计代码；CSV读取精度、配对顺序与参考表须比较通过后，才能报告统计重建成功。本次新增入口尚未执行，不能提前称为已复现。

10月8日下午的新选参/正式/补充run现存，但与本文采用的旧run身份不同，未复制为本文原数据，也未用来填补缺口。完整原MAT复现应优先找回备份中的上述旧目录，再在另一个工作目录按原清单核对哈希与恢复日志。不要重新选参或重新仿真并给新结果冠以旧run_id。

其他早期phase/preflight程序有各自历史输入依赖。本包保存全部冻结代码，未宣称每个历史入口的全部数据依赖已齐全。当前核查范围是本文主/补充统计和现存证据归档。
''')
write('paper_statistics.m', '''function result = paper_statistics(mode)
%PAPER_STATISTICS Portable statistics-only entry for the adopted paper.
% Default Check inspects inputs only. Explicit Run recomputes bootstrap tables.
% No plant simulation, selection, replay, or original-source reconstruction.
if nargin < 1, mode = 'Check'; end
root = fileparts(mfilename('fullpath'));
previous = path; cleanup = onCleanup(@()path(previous)); %#ok<NASGU>
addpath(fullfile(root,'tools'));
result = portable_statistics(root, mode);
end
''')
write('README.md', '''# 三电机论文独立复现包

打包日期：2026-10-11。原工程 `D:/Three motors journal`；独立目录 `D:/三电机论文复现包_20261011`。使用复制与原字节提取，原代码和证据未移动、未修改。本次未运行MATLAB、仿真、选参或bootstrap。用户已改为继续本对话；摘要供查阅。

## 先看这几项

- [本次对话关键信息](本次对话关键信息.md)
- [实际复现边界与缺失输入](MISSING_INPUTS.md)
- [完整Markdown论文](paper/manuscript/deliverables/三电机共同叶片变桨协调控制论文_20261009.md)；同目录有Word及5幅图。
- [硕士延续方案](planning/masters_plan_20261010/研究延续与硕士论文方案_20261010.md)
- [程序与数据索引](程序与数据索引.md)
- [打包核验记录](PACKAGE_QA.md)

## 使用方法

先运行离线校验（Python 3.9及以上，仅标准库，无需安装包）：

```powershell
python "D:\\三电机论文复现包_20261011\\check_package.py"
```

若电脑没有python命令，本机已核实的Python路径为 `C:/Users/xuan1/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe`。包不依赖这个绝对路径；在其他电脑使用自己的Python即可。校验只检查文件哈希、ZIP CRC及四份CSV的配对结构，不运行MATLAB、不估计区间、不验证MAT内容。

MATLAB切换到本包根目录，再做输入预检查：

```matlab
cd('D:/三电机论文复现包_20261011')
paper_statistics('Check')
```

只有希望重新计算统计表时才执行下面的显式入口。它用保存CSV与冻结统计程序进行2000次配对bootstrap，写入新 `outputs/statistics_<时间戳>`，与历史导出表比较；不会生成仿真轨迹：

```matlab
paper_statistics('Run')
```

上述MATLAB入口本轮只做静态审查，**尚未运行**。历史环境为MATLAB R2021b/PCWIN64；本机MATLAB为 `E:/matlab/bin/matlab.exe`。完整历史环境及工具箱列表保存在 `evidence/authority_run/metadata.json` 与 `docs/research/environment.json`，是当时的记录，并非本次全工具箱许可检测。统计代码使用MATLAB表、rng和自带分位数实现；仿真主体为MATLAB函数/RK4，冻结包没有必须加载的SLX模型。Parallel工具箱只涉及部分批次调度；历史并行启动失败曾以独立进程恢复。不要把环境中安装过某工具箱直接当作每条入口必需。

## 内容和来源

|目录|用途|
|---|---|
|`code/frozen`|权威S7 source_snapshot.zip的136个MATLAB文件，逐文件匹配原code_manifest及完成时清单，无修改|
|`evidence/authority_run`|本文采用的S7归档完整副本，含四阶段CSV/MAT、两条重放raw/config、图表、663项历史检查和日志|
|`evidence/supporting`|历史反例、压力试验、121项测试记录；与权威主/补充队列分开|
|`paper/manuscript`|完整Markdown/Word、含图包、写作来源副本、引用检查、最终17页版式核验材料|
|`planning`|文献对比、李奔论文文本证据、硕士延续方案与计划风险|
|`docs/research`|已有参数/方法/协议、原审查、崩溃及修正记录和已获取文献来源|
|`tools`|新增便携统计入口实现及输入盘点说明|
|`package_manifest.json`|包内冻结文件相对路径、字节数及SHA256，附复制/ZIP成员来源|

原始元数据、源码和写作历史脚本中的旧绝对路径保留，供追溯。新校验与统计入口按本包根目录解析相对路径，不依赖旧D盘目录、LATEST或当前项目defaults。Word排版构建/WPS导出脚本保存在原归档目录，仍含原机器依赖；已交付Word可直接使用，重新构建版式需要先适配依赖和路径。`full_render/final_pages`才是最终17页，`full_render`中早期18页图片是修改前历史，不混为最终结果。

完整原MAT重建目前缺少五个旧run目录，见MISSING_INPUTS.md。不要直接把 `code/frozen/run_reproduce.m`、`fuxian.m` 或phase/full/resume入口当作本包一键完整复现命令。不能将本次打包、哈希通过或保存的历史检查通过写成重新验证全部原始仿真、真实设备安全性或整体容错能力。

## 研究约束

对象为同一共同叶片的三PMSM柔性支路。所有参数与随机范围是研究假设；控制器只使用量测、参考、报告容量及固定名义参数。保留反例、瞬时过流、失败/非有限处理及阶段边界。N200主阶段和三个N40补充阶段独立，不合并。已确认的论文配置不变：简体中文正文8000–10000字、英文摘要、顺序编码引用、Markdown与Word。候选硕士方法尚未定案，目标2027年8月完成核心证据与完整稿、2028年6月毕业，台架/HIL资源未确认。
''')
write('程序与数据索引.md', '''# 程序与数据索引

论文对应的是 `evidence/authority_run` 中的旧来源导出，不是原工程当前defaults指向的新run。冻结代码取自同一权威run的source_snapshot.zip。

|任务|入口/目录|输入与限制|
|---|---|---|
|本包完整性与CSV结构校验|`check_package.py`|仅Python标准库；不运行数值实验|
|四阶段统计重建|`paper_statistics.m` → `tools/portable_statistics.m`|默认Check；Run才使用CSV/MAT配对身份并重新bootstrap，入口本次未运行|
|主阶段逐样本指标|`evidence/authority_run/rebuilt_paired_metrics.csv`|200个案例×5方法=1000行；含失败分类|
|三个补充阶段|`evidence/authority_run/paper/phase94_n40`、`phase95_n40`、`phase96_n40`|各40案例×3方法=120行；paired_metrics_copy.csv、paired_data.mat及参考统计表|
|主阶段已保存统计|`evidence/authority_run/formal_statistics`|method_summary、paired_comparisons、failure_counts及统计MAT|
|主阶段原统计代码|`code/frozen/source/+study/statistics.m`|种子930999，2000次共享案例索引的配对percentile bootstrap|
|补充统计代码|`code/frozen/source/+repro/phase_statistics.m`与phase_definition.m|种子941999/951999/961999，明确方法ID与案例顺序|
|已有两条6秒重放|`evidence/authority_run/replay/job_000004_*`、`job_000005_*`|静态/动态各一条raw、config、check及历史比较，未在本轮重放|
|对象与量测|`code/frozen/source/+pitch`|14状态对象、dq电流环、柔性支路、积分器、指标|
|协调控制与QP|`code/frozen/source/+coord`|动量观测器、11状态名义预测器、可行集合与自编三变量QP/投影|
|传统方法|`code/frozen/source/+baselines`|带相同容量约束包装的主从、速度耦合、自定义均衡基线；非文献完整复刻|
|采样/公平选参/执行|`code/frozen/source/+study`及run_phase80/82/90/94/95/96|原配置/选参/任务MAT缺失；代码齐全不等于旧输入齐全|
|原始证据审查与图表|`code/frozen/source/+repro`、`+paper`、`+audit`及run_reproduce.m|完整重建需找回旧run，不能以CSV伪造raw来源|
|历史模块测试|`code/frozen/tests`及run_tests.m|代码与历史121/121记录保留，本轮未执行测试；某些测试会生成小仿真或随机样本|
|李奔旧程序|`code/frozen/legacy/original`和`legacy/corrected`|独立原版与修正版，勿混为当前三柔性支路正式队列|

主要贡献是从转速同步转向共同叶片实际输出力矩协调，并在报告容量约束下比较静态与动态预测分配。主阶段dynamic−static力矩份额偏差RMS的配对均差约−395.861 Nm，区间约[−425.496,−366.691]；角度差区间跨0，不支持额外跟踪优势。Phase95的Kp=Ki=0仍有投影回算记忆，只有Phase96的v3是分配层真正纯前馈。不能将三个补充结果当作同一批样本上的连续增益累加。

完整方法、变量定义和数据解释在论文、`docs/research/implementation_spec.md`、`study_methodology_stage6.md`、`parameter_final_table.md`及统计代码中；本包摘要保留其适用范围。
''')
write_json('copy_provenance.json', {'created_utc': datetime.now(timezone.utc).isoformat(),
    'original_project': str(PROJECT), 'destination': str(DEST), 'files': provenance,
    'unadopted_later_runs_copied': False, 'simulation_executed': False, 'bootstrap_executed': False})
print(json.dumps({'destination':str(DEST),'copied_or_extracted_files':len(provenance),
    'frozen_m_files':len(extraction_rows),'missing_adopted_runs':len(missing)}, ensure_ascii=False))
