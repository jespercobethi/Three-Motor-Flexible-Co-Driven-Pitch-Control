> 当前写作任务接续：先读 PAPER_REWRITE_HANDOFF_20261008.md。用户已确认简体中文约8000–10000字、英文摘要、编号引用、Markdown及Word。论文重写与Word交付尚待核验完成；下文为已完成工程证据。

# 三电机期刊研究接续：独立复核修正完成

更新2026-10-08。根D:/Three motors journal，MATLAB E:/matlab/bin/matlab.exe R2021b。对象为同一叶片三PMSM三柔性支路。无后台仿真，论文未投稿。

## 1. 先读
HANDOFF.md、IMPLEMENTATION_STATUS.md、docs/correction_completion_20261008.md、paper/论文初稿.md。原独立问题证据docs/reviews/20261007/project_delivery_review.md保留，不覆盖发现时结论。

## 2. 最新证据
|内容|目录|验收|
|---|---|---|
|原正式|s6_formal_20260930_172819_449|N200×5，原软件协议|
|Phase94|s6_observer_pi_full_20261001_124335_395|26/26，N40×3|
|Phase95旧记忆版|s95_pi_lowerbound_full_20261002_141721_894|11/11历史协议，定义解释已纠正|
|Phase96纯前馈|s96_pure_feedforward_full_20261007_175401_272|64/64含原子恢复，8验证+N40×3|
|最终tests|s7_tests_20261008_115752_931|121/121，exit0|
|最终reproduce|s7_reproduce_20261008_122133_202|663/663，exit0，1486来源SHA/636数字映射|

均在results/。原S5仍38/40 FAIL；S0–S6、N200、94/95 full未重跑。默认repro来源固定，不要误用coord.defaults旧candidate_v1为最终选参。

## 3. 三项修正
显式方法/案例配对核对Phase94主dynamic−PI，保存完整类别/失败分母/CI、原子与提交配置、所有补充来源。
匹配原raw再重放；缺参考为NaN NOT_VERIFIED；静态/动态首样本各6s所有状态/τ/主指标实际0差。
旧v2_ext Kp=Ki=0仍有Kaw投影回算积分，原数据不改称纯前馈。新capacity_feedforward_v3每拍ρ可行投影无分配积分，上一次指令只约束slew。

## 4. 科学结论
原N200 dynamic−static份额−395.861Nm，CI[−425.496,−366.691]；角度跨零；相对主从份额跨零。
Phase94 dynamic−v1 PI−602.847Nm；0/40更差，角度跨零。
Phase95 dynamic−旧记忆版−426.403Nm，不能用于纯前馈结论。
Phase96 dynamic−真正纯前馈−356.749895Nm，CI[−422.605516,−292.461065]，0/40更差；角度差−3.150812e−6deg，CI[−9.689192e−6,+4.483710e−6]，11/40更差。
Phase96纯前馈−记忆版份额−9.027865Nm，CI[−16.192480,−3.433914]。各阶段不合并、不相加、不单归因ZOH。

## 5. 故障与恢复
Phase96母进程native−1073740940，但原worker完成120原子行/4DONE/0workerFAIL；工程外恢复脚本核对原cfg/jobs/SHA/原有135M源码后恢复统计，0条重仿。首次外置恢复列/行维度错已保留。新严格重放曾单行struct2table空字段出错，AsArray与真实CSV回归解决。一批S7在SUCCESS写出后native−1073741819，另存PROCESS_NATIVE_FAILURE.json。最终使用仅本会话-softwareopengl完成exit0；不修改全局图形偏好，不断言根因已消除。

## 6. 论文/范围
修订paper/论文初稿.md补关键公式/实际与指令区分/新确认表/真实图表/约束代价/题录。图形来源最终S7包，paper/figures/为展示副本，数字从evidence_numbers.csv追溯。
机械范围是假设，不是制造公差；反电势/Kt/RMS及2019全文仍开放。仅软件局部/数值证据，无全局切换稳定、硬实时、整机容错、全程不越流、效率/寿命或实物主张。原论文4.4.3与Gambier2025已有三/多执行器，不写首次。学位论文机构/书版及具体期刊格式待核，不自动投稿。

## 7. 命令
cd('D:/Three motors journal'); run_tests; run_reproduce('paper')。
如R2021b批处理出现native问题，可参考最终启动日志的-softwareopengl，仅本会话。不要再次运行旧full或resume已SUCCESS运行。未来变更方法必须新协议、新版本、新独立种子，当前所有数据集均已观察。

