# 三项独立复核问题修正交付

更新：2026-10-08。控制/统计/真实重放问题已修正并实际验收；原S0–S6、N=200、Phase94/95 full未重跑，历史失败与原始结果保留。论文已同步，但真实参数、电气定义、2019全文和期刊格式仍开放，未投稿。

## 修正与真实验收

|问题|修正|证据|
|---|---|---|
|Phase94误用static−PI|按method_id/case_id重建，核对原子MAT/提交jobs/冻结统计/CI，主比较为dynamic−PI −602.846982Nm|phase94_n40/checks.csv，方法/行顺序置换与注入CI错误拒绝测试|
|无原轨迹重放填0|缺参考为NaN/NOT_VERIFIED；实际选静态4/动态5，各6s，配置/网格/x/τ/主指标完整比较，保存新raw|replay_checks.csv两行全PASS且差值0；15项专门漂移/缺失/单行持久化检查|
|Phase95旧“纯前馈”定义|旧v2_ext仍保留回算记忆，不改写原数据；新增无分配积分capacity_feedforward_v3|Phase96新种子、0训练、8验证、40×3确认，旧4方法2.5s前缀0差|

最终统一测试：results/s7_tests_20261008_115752_931，121/121，MATLAB exit=0。修正期间先前120/120及首次复现的单行struct2table持久化失败均保留，不覆盖为成功。

最终统一复现：results/s7_reproduce_20261008_122133_202，663/663，MATLAB exit=0；消费来源1486条SHA，数字映射636项，原N=200与三个N=40分别成节。恢复记录/脚本快照也纳入来源SHA。数值图已查看，修复长刻度和纵轴标签挤压，论文使用由该run生成的图。

## 新纯前馈独立结论

Phase96：results/s96_pure_feedforward_full_20261007_175401_272。64/64含门禁和原配置恢复检查，0/120记录软件门槛失败，不是工程失效率为零。

主比较dynamic−pureFF份额RMS：−356.749894655531Nm，边际95%区间[−422.605516170788,−292.461064599162]，动态更差0/40。角度差−3.15081163043841×10^-6deg，区间[−9.68919201882327×10^-6,+4.48370988538025×10^-6]跨零，动态更差11/40。支持本假设样本中整体协调链的出力收益，仍不支持额外跟踪或ZOH独立贡献。

纯前馈−旧记忆版份额差−9.027865Nm，区间[−16.192480,−3.433914]；它们确为不同方法定义，不能重新标旧Phase95为纯前馈。各阶段差值不能相加或合并成更大盲测。

## 原生退出与恢复记录

- Phase96主进程−1073740940，原worker继续完成120/120、4DONE/0workerFAIL。仅由原子结果恢复汇总，0条重仿；原cfg/预冻结SHA及原有135源码哈希一致。记录main_process_native_failure.json及recovery_run.log。
- 首次外置恢复脚本的struct列/行合并失败，保存RECOVERY_FAILURE_first_attempt.txt和脚本快照；修外置脚本后64/64成功，D控制源码未改。
- 首次修正复现因R2021b单行struct2table空字段报错，新增AsArray持久化与实际CSV回归后解决。
- 一次复现663项和SUCCESS写出后，MATLAB退出阶段发生−1073741819，记录PROCESS_NATIVE_FAILURE.json；不能把SUCCESS单独当作进程正常退出。
- 最终批处理用仅本次启动的-softwareopengl完成并exit=0，runtime_graphics.json确认软件渲染。未保存全局图形偏好、未安装/升级MATLAB或工具箱。异常根因未定位，不能声称彻底修复MATLAB原生问题。[MathWorks启动说明](https://www.mathworks.com/help/matlab/ref/matlabwindows.html)、[旧版图形排障与本会话选项](https://www.mathworks.com/matlabcentral/answers/380202-why-does-matlab-crash-when-plotting-with-intel-drivers)。R2025a起该参数不再有效，此处环境明确为R2021b。

## 论文与后续边界

paper/论文初稿.md补观测/ESO/治理/预测矩阵/QP/电流环/指标窗口与实际力矩和指令区分；历史记忆版与新纯前馈分列，补新确认表、主区间图、代表轨迹、约束代价表及来源。fig_information_flow.svg补合法闭环路径与N·Kt换算。近邻题录修正，未读/未匹配输入移reference_verification_pending.md。

仍不作首次三电机、全面最优PI、全程不越流、整机容错、全局切换稳定、硬实时、节能、寿命或实物验证主张。真实参数/反电势/Kt/RMS和2019全文未因软件通过而补齐；目标期刊格式及学位论文机构题录仍待核，不自动投稿。

原独立审查docs/reviews/20261007/project_delivery_review.md保留其发现时状态。本交付说明记录后续修正，不能覆盖历史问题或失败证据。
最终只读输入复核：原65文件SHA-256及大小65/65一致，证据docs/corrections_20261007/final_readonly_verification_20261008.csv。
