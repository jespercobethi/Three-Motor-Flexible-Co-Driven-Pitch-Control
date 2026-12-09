# 旧论文独立复现包输入盘点

日期：2026-10-11。本子任务只读盘点；未启动MATLAB、仿真、重放或自助重采样，未安装依赖，未改原项目。统计入口源码仅静态编写，标为待根代理审查/未运行。

## 确定的来源边界

原根：D:/Three motors journal。旧论文数值权威目录为 results/s7_reproduce_20261008_122133_202/。不得用后续新run替换它。

以下5个原来源目录当前缺失：

- results/s5r_20260930_165438_315（原选参）
- results/s6_formal_20260930_172819_449（旧N200）
- results/s6_observer_pi_full_20261001_124335_395（Phase94）
- results/s95_pi_lowerbound_full_20261002_141721_894（Phase95）
- results/s96_pure_feedforward_full_20261007_175401_272（Phase96）

当前 source/+repro/defaults.m 已明确指向10月8日下午的新目录，包括 s6_formal_20261008_153032_765、s6_observer_pi_full_20261008_171009_307 等。直接调用当前 run_reproduce 或使用LATEST会引入不同来源。独立包应采用权威包 source_snapshot.zip 的冻结源码，显式绑定旧权威数据；历史manifest的绝对路径是出处记录，不应成为便携入口的运行依赖。

## 可用统计输入与身份

下表路径相对旧权威目录。每个CSV含 case_id、method_id、两个主要指标和完整失败标志；当前根代理的离线检查回报四CSV案例/方法顺序与失败分类通过。本子任务核读了原统计函数的字段及顺序契约，没有重估统计。

|阶段|逐样本CSV|规模与显式方法顺序|种子|
|---|---|---|---:|
|N200|rebuilt_paired_metrics.csv|200组×5：master_capacity_pi、v2_capacity_adapted、balance_capacity_pi、static_capacity_ladrc、dynamic_capacity_ladrc|930999|
|Phase94|paper/phase94_n40/paired_metrics_copy.csv|40组×3：static_capacity_ladrc、dynamic_capacity_ladrc、observer_torque_pi_v1|941999|
|Phase95|paper/phase95_n40/paired_metrics_copy.csv|40组×3：dynamic_capacity_ladrc、observer_torque_pi_v1、observer_torque_pi_v2_ext|951999|
|Phase96|paper/phase96_n40/paired_metrics_copy.csv|40组×3：dynamic_capacity_ladrc、observer_torque_pi_v2_ext、capacity_feedforward_v3|961999|

原统计函数必需字段：case_id、method_id、angle_rmse_deg、capacity_share_rms_Nm、numeric_failure、optimization_failure、current_failure、voltage_failure、speed_failure、tracking_failure、failure。phase_statistics还兼容physical_failure；现有逐样本导出也含该字段。其余电流/电压/速度、短缺、电能、计时等指标继续完整保留，不只复制两列主指标。

N200为sample-major五方法顺序，study.statistics明确拒绝方法顺序、案例配对或预算不符。补充阶段repro.phase_order通过显式case_id/method_id对齐并拒绝重复、缺失和额外行；不能按指标排序案例，不能在MAT身份缺失时猜测来源。

## 当前确实存在的MAT与重放材料

- formal_statistics/paired_data.mat：9,860,886字节。
- formal_statistics/statistics_summary.mat：4,615字节。
- paper/phase94_n40/paired_data.mat：1,832,376字节；statistics_summary.mat：6,251字节。
- paper/phase95_n40/paired_data.mat：2,113,582字节；statistics_summary.mat：6,583字节。
- paper/phase96_n40/paired_data.mat：2,111,851字节；statistics_summary.mat：6,495字节。
- replay/job_000004_raw.mat：21,483,470字节；job_000004_config.mat与job_000004_check.mat均存在。
- replay/job_000005_raw.mat：21,525,886字节；job_000005_config.mat与job_000005_check.mat均存在。
- replay/replay_summary.mat、replay/replay_checks.csv、replay/replay_gate_checks.csv均存在。

保存代码表明paired_data.mat包含values、metrics、ids、sample_ids、failure_flags、bootstrap_uniform/索引/均值、种子和B等冻结统计材料。入口运行时应读取其样本/方法/seed身份进行核对；本子任务没有实际加载MAT成功或再次核验其所有变量。bundled Python未安装scipy，未因此安装新库、另换环境或运行MATLAB。

现有replay_checks.csv记录job4=首样本强静态、job5=首样本动态，两者完整6 s重放曾为PASS且记录误差为0；其原对照路径为缺失的旧N200目录中的test_s001_m4.mat与test_s001_m5.mat。可以保存现存两条重放raw作为有限轨迹材料，不能重新声称与当前存在的旧原始参考比较，也不能当成1000条原确认轨迹齐全。remeasured_trace_metrics.csv仅保留8条原示例轨迹的指标，不能替代其完整时间序列。

## 需要一并保留的资料

权威目录建议整体复制：四阶段CSV与统计MAT、已有PNG/PDF图形、evidence_numbers/evidence_sources、constraint_cost_profile、metadata、tests、run.log、SUCCESS、source_manifest_before/after、code_manifest与source_snapshot.zip。保留原文件字节及原SHA，不改历史路径/失败记录。原代表轨迹图可随包展示；仅凭四CSV和两条重放raw不能重建原四类共8条示例轨迹图的全部曲线。

最小统计源码依赖为冻结的：
- source/+study/statistics.m（N200）
- source/+repro/phase_statistics.m（独立N40）
- source/+repro/phase_order.m
- source/+repro/write_text.m
- source/+repro/phase_definition.m（比较定义参照；便携入口显式携带相同定义）

统计函数使用MATLAB基础table/string/rng等功能，不调用对象积分、控制器或QP求解。完整原source_snapshot也应保留，便于审计其他原程序；不能把code_at_completion误认为含完整源码，该目录目前只有code_manifest.csv。

run_reproduce即使DoReplay=false仍要求原选参、jobs/config/原子MAT与部分原raw，并调用load_formal重新量测原轨迹及pack_phase_comparison。它不是“仅CSV重建统计”的入口；旧来源缺失时不能通过换默认目录伪装完整复现。

## 最稳妥的便携入口

包根paper_statistics.m包装 portable_statistics(packageRoot, mode)，默认mode=Check。数据固定为 evidence/authority_run，源码固定为 code/frozen/source。Check只检查存在性、CSV必需字段、固定N/方法、失败标志及保存MAT中的caseIDs/ids/seed；不调用统计函数、rng、仿真或重放。先配合包根标准库check_package.py核验输入和冻结源码字节SHA。

显式paper_statistics('Run')才调用未改动的study.statistics/repro.phase_statistics，四阶段分别输出到新outputs/statistics_<timestamp>/；与各阶段冻结method_summary/failure_counts/paired_comparisons及主primary_comparison比较，容差沿用1e-9绝对加1e-10相对。固定2000次、固定种子、配对顺序及type-7分位规则；各阶段不合并，有限失败保留，非有限对按指标排除但留在失败分母。MATLAB版本/RNG差异或CSV显示精度导致不一致时应留失败日志，不能放松来源或偷偷改数据。

这种Run属于旧导出指标的统计重建，不是新实验或旧原始MAT全链复现。根代理应最后静态审查portable_statistics.m；本轮入口明确未执行。若后续要完整原MAT复现，必须先恢复5个原来源及原原子/轨迹材料，独立验证配置和源码身份后再决定是否重放。

