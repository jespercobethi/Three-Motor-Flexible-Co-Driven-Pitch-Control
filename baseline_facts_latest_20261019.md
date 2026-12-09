# 基线结构及整定网格：只读事实核对

核对日期：2026-10-19。范围仅限最新两刊五千字稿、现存冻结源代码 ZIP、候选网格 CSV 及冻结选择 MAT；没有运行仿真、整定或重采样，没有改动论文或冻结文件。本报告不作同行审稿。

## 核对结论

用户本轮拟替换的3.1节文字，与现存冻结实验有两处明确冲突：

1. 主实验的“转矩均衡PI”使用**名义弹性、阻尼关系估计支路转矩**，均衡比例/积分增益为 **0.15 / 0.6 s⁻¹**，不是式(3)的动量差观测误差与 **0.05 / 3 s⁻¹**。其投影后总指令差反算系数为各方法自身速度环带宽：主从PI为24 s⁻¹、均衡PI为12 s⁻¹；不是统一60 s⁻¹。后者0.05 / 3 / 60属于另外的“同观测器直接转矩PI”补充对照。
2. 直接转矩PI的真实初始候选网格为 **Kp∈{0.05,0.15,0.3,0.6}、Ki∈{3,9,27} s⁻¹**；用户本轮的{0.05,0.1,0.2,0.4}与{3,6,12}不是冻结网格。真实选择仍是0.05和3，均落在真实网格下界。扩展网格为Kp∈{0,0.01,0.02,0.05}、Ki∈{0,1,3} s⁻¹，选择0/0且保留60 s⁻¹反算状态。

最新两刊五千字稿的3.1节目前均保留了上述真实结构、真实增益和真实网格。

## 路径及行号

以下工作树源码经逐字节比较，均与两个现存正式运行的`source_snapshot.zip`同名条目相同：

- `D:/Three motors journal/results/s6_formal_20261008_153032_765/source_snapshot.zip`
- `D:/Three motors journal/results/s6_observer_pi_full_20261008_171009_307/source_snapshot.zip`

因此以下工作树路径/行号也适用于ZIP内同名源文件。

|待核对事实|直接证据|
|---|---|
|均衡PI用名义弹性、阻尼估计转矩|`D:/Three motors journal/source/+baselines/step.m:34`：`tauhat=P.k.*(y.theta./P.N-y.beta)+P.c.*(y.omega./P.N-y.beta_dot);`|
|均衡PI使用相对三支路均值的误差，积分/补偿去均值|同文件38–43行|
|均衡PI补偿限幅为最小名义支路能力30%|同文件42行|
|均衡PI固定增益0.15、0.6|`D:/Three motors journal/source/+pitch/parameters.m:17`：`ctrl.balance_kp=.15; ctrl.balance_ki=.6;`|
|主实验整定只扫描速度带宽和位置增益，没有把均衡增益改成0.05/3|`D:/Three motors journal/source/+study/candidate.m:3`、4–11行；读取默认参数后，仅对相应方法设置带宽/位置参数|
|主从PI使用支路1折算角速度反馈，主轴取总转矩三分之一，从轴沿用前周期主轴值|`D:/Three motors journal/source/+baselines/step.m:27`–36；不是先按时变上报份额构成原始主从结构|
|偏差耦合含逐轴ESO、相对均速PID补偿|同文件12–25行；补偿系数0.85、8、0.045，微分滤波0.002 s|
|三种基线的限幅投影共同包装|`D:/Three motors journal/source/+baselines/projected_step.m:5`–9：先运行原基线，求可行集，再使用`f.rho*f.total+(Ur-mean(Ur))`作投影目标；并非仅逐项裁剪|
|仅主从与均衡PI附加共同总指令差反算；系数P.wc|同文件10–13行，条件`~strcmp(method,'legacy_v2_adapted')`；反算项`dt*P.wc*(sum(U)-sum(Ur))`|
|直接转矩PI真实初始网格|`D:/Three motors journal/run_phase94_candidate.m:4`：`kp=[.05 .15 .3 .6];ki=[3 9 27];`；第6行固定`P.torque_pi_kaw=60`|
|预冻结协议与该网格一致|`D:/Three motors journal/docs/phase94_protocol.md:25`–29|
|实际归档12组候选|`D:/Three motors journal/results/s6_observer_pi_full_20261008_171009_307/candidate_grid.csv:1`–13|
|实际原网格最优0.05/3/60|同运行`selection.csv:2`：`1,0.605078698459442,0.05,3,60`|
|直接转矩PI确实用动量重构转矩的份额误差和60 s⁻¹反算|`D:/Three motors journal/source/+coord/allocate_observer_pi.m:22`–24：`error=f.rho*sum(tauhat)-tauhat`、积分/前馈；第37行：反算含`P.torque_pi_kaw`|
|扩展网格与选择|`D:/Three motors journal/run_phase95_candidate.m:5`–7；`D:/Three motors journal/results/s95_pi_lowerbound_full_20261008_174230_216/candidate_grid.csv:1`–13；同运行`selection.csv:2`为`1,1.09885106319671,0,0,60`|

### 冻结MAT字段交叉核对（只读取，不执行MATLAB）

使用`scipy.io.loadmat(..., simplify_cells=True)`只读：

- `D:/Three motors journal/results/s6_formal_20261008_153032_765/frozen_selection.mat`：`selected{1}.wc=24`；`selected{3}.wc=12`、`balance_kp=0.15`、`balance_ki=0.6`。
- `D:/Three motors journal/results/s6_observer_pi_full_20261008_171009_307/frozen_selection.mat`：`selected{3}.torque_pi_kp=0.05`、`torque_pi_ki=3`、`torque_pi_kaw=60`。

这里MAT没有“文本行号”；字段路径是直接定位。主实验`selected{3}`与补充实验`selected{3}`分别属于不同冻结文件，不应混淆。

### 与ZIP完全相同的源码SHA-256

|相对路径|SHA-256|
|---|---|
|`source/+baselines/step.m`|`e1583f705fa7262bc26821052a445b14462b4e7930f9a96d815f9fe7bb389dff`|
|`source/+baselines/projected_step.m`|`556ea156bfa044db1f685c328d96245c0e6aeee1980f7278e0d23f843d26e668`|
|`source/+pitch/parameters.m`|`ac296d410b8495e35003eef3f4edee8e506c7bfefef1951bc12e3aa97723457d`|
|`run_phase94_candidate.m`|`2f48754d60c9313a3f5284e89adedbf1c290f465cc842997532b02e8ca1a1bf6`|

`source/+study/candidate.m`也已与正式运行ZIP内条目逐字节比较相同。

## 最新两刊稿定位

目录：`D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015/五千字压缩与单栏图表_20261019/`

- `三电机共驱叶片变桨协调控制仿真研究_电工电能新技术_五千字紧凑单栏图表稿_20261019.docx`：SHA-256 `6986b99699c9be353f05699c424b11ef6c4f1cc57cfef8c75f55a6ed595d4e82`；`w:body/w:p`按1起计数，87段是基线结构，92段是PI网格。
- `三电机共驱叶片变桨协调控制仿真研究_电气传动_五千字紧凑单栏图表稿_20261019.docx`：SHA-256 `47a6c263a497a22a8cb072599ababdf7146c3a567095f8b2da480d959b0186a9`；92段是基线结构，97段是PI网格。
- 同目录`压缩全文_电工电能新技术_20261019.txt:99`、104与`压缩全文_电气传动_20261019.txt:103`、108有对应可按文本行号复核的内容。两份DOCX正文已独立读取，不只依赖TXT副本。

上述核对没有证明文献复现等价性，也没有重新核验实验结果；只确认“论文拟写的控制结构/增益/网格”与现存冻结实现是否一致。
