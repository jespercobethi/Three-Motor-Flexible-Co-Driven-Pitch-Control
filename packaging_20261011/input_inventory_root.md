# 打包时的实际输入盘点

核查日期：2026-10-11。根目录以独立包为基准。本次没有执行MATLAB、仿真、重放、选参或重采样。

|证据|实际文件|当前状态|
|---|---|---|
|主阶段逐样本指标|evidence/authority_run/rebuilt_paired_metrics.csv|1000行，200个案例，每案例5方法，顺序与ID静态检查通过|
|主阶段统计MAT|evidence/authority_run/formal_statistics/paired_data.mat、statistics_summary.mat|存在、复制前后SHA一致；内容本轮未加载|
|Phase94逐样本与统计MAT|evidence/authority_run/paper/phase94_n40/paired_metrics_copy.csv、paired_data.mat、statistics_summary.mat|120行，40案例×3方法；文件存在且SHA一致|
|Phase95逐样本与统计MAT|evidence/authority_run/paper/phase95_n40/paired_metrics_copy.csv、paired_data.mat、statistics_summary.mat|120行，40案例×3方法；文件存在且SHA一致|
|Phase96逐样本与统计MAT|evidence/authority_run/paper/phase96_n40/paired_metrics_copy.csv、paired_data.mat、statistics_summary.mat|120行，40案例×3方法；文件存在且SHA一致|
|已保存两条重放|evidence/authority_run/replay/job_000004_*、job_000005_*|各含raw/config/check MAT，6秒静态与动态；本轮未加载或再运行|
|旧MATLAB源码|evidence/authority_run/source_snapshot.zip → code/frozen|136成员，ZIP CRC与起止code_manifest一致，逐成员SHA一致|
|完整原始数据|五个旧选参/主/补充run|原根目前不存在；本包未恢复，见MISSING_INPUTS.md|

四组CSV共有相同的主指标、case_id、method_id、七种统计失败分类和附加物理失败/成本字段。主指标是angle_rmse_deg与capacity_share_rms_Nm，后者不是旧share_rms_Nm的简单改名。所有失败样本必须按冻结统计代码处理；不得只取PASS行。

方法顺序分别为：

- 主阶段：master_capacity_pi、v2_capacity_adapted、balance_capacity_pi、static_capacity_ladrc、dynamic_capacity_ladrc。
- Phase94：static_capacity_ladrc、dynamic_capacity_ladrc、observer_torque_pi_v1。
- Phase95：dynamic_capacity_ladrc、observer_torque_pi_v1、observer_torque_pi_v2_ext。
- Phase96：dynamic_capacity_ladrc、observer_torque_pi_v2_ext、capacity_feedforward_v3。

新统计入口从保存的paired_data.mat核对ids、sample_ids、metrics、values、failure_flags与bootstrap_seed/replicates，再严格核对CSV的样本序和方法序。若保存MAT缺字段、案例不一致、主指标或失败分类不匹配，则停止，而不是推断或重建原始配置。Run输出新目录，与保存的method_summary、failure_counts、paired_comparisons逐列比较；四阶段独立，种子930999/941999/951999/961999，各2000次。

入口只重新计算描述统计与配对bootstrap，不重算逐轨迹指标、不重跑模型、不核验1000条原子任务、不找回缺失的选参/提交配置/原轨迹。因此即使未来比较通过，也只可报告“保存指标的统计重建通过”。本轮该入口尚未执行，也未运行MATLAB语法检查器；完成的是源码接口与字段的静态审查。

当前原工程的source/+repro/defaults.m已经改指2026-10-08下午的其他run。独立包使用旧权威source_snapshot及显式CSV/MAT路径，不依赖当前defaults或LATEST。原始历史代码维持原字节；两套来源身份不能交换。
