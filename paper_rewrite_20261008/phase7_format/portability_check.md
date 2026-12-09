# 交付包可移植性核对

检查日期：2026-10-09。结论：**PASS**。

只读检查 `论文完整交付包_20261009.zip` 与当前 `deliverables/`。ZIP 大小为 1,481,993 字节，SHA-256 为 `3a427fe25714910d50f05b3142f991005d261eb2ae7ed78876bff0df6b42448f`。

|检查项目|结果|
|---|---|
|ZIP CRC|8/8条目一致；`zipfile.testzip()` 未发现损坏条目|
|条目路径|全部为相对路径，无绝对路径、盘符路径、`..`父级组件或大小写重复条目|
|Markdown|ZIP与当前文件字节及SHA-256完全一致|
|DOCX|ZIP与当前文件字节及SHA-256完全一致|
|5个图件|全部存在，ZIP与当前文件字节及SHA-256完全一致|
|Markdown图片引用|ZIP与当前正文的5条引用一致，均为包内 `figures/*.png` 相对路径|

Markdown SHA-256：`3adf0cfd7544cca79a4ff269b93ec4b13dd27780437d05f04cc61bb6932dba68`。  
DOCX SHA-256：`b07d308d693afe6ea3e3756db90eb39ae927204bbfe845ab7432857f96ef5851`。

5个图件为 `fig_structure_three_branch.png`、`fig_information_flow.png`、`primary_zoom.png`、`representative_trajectories.png`、`phase96_methods.png`。图件目录与Markdown处于同一包的相对层级；移动整个写作归档或完整解压交付包并保留该结构，不会破坏这些Markdown图片路径。

本次仅核对压缩包完整性、条目路径和文件字节身份，没有修改论文、解压覆盖文件、写入D盘、执行仿真或重算统计。逐条CRC、完整SHA及路径结果见 `portability_check.json`。这是同一任务内的文件核对，不是新的研究验证。

