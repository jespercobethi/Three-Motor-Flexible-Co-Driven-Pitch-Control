# 三电机柔性共驱变桨转矩重构与预测协调控制*

庄云龙^1，李 涛^1，王一存^1，谢卫才^1,2*，许志伟^1,2  
（1.湖南工程学院电气与信息工程学院，湖南湘潭 411104；2.湖南工程学院风力发电机组及控制湖南省重点实验室，湖南湘潭 411104）

**摘　要**：针对三电机柔性共驱变桨在参数摄动、单支路降额及迟报下各支路叶根实际轴矩偏离上报能力比例的问题，在14阶机电耦合模型上提出无轴矩传感器的动态预测分配法。由角动量差重构支路轴矩，上层采用共同角动量自抗扰与参考折减生成总请求，下层基于11阶模型15 ms单点预测构造无等速惩罚凸二次规划并闭式KKT求解。200组盲测中，叶片侧比例偏差均方根降至607.46 N·m（0/200越限），较静态加权最小二乘、含等速惩罚法及4种文献适配法降14.38%～49.60%，较三步预测控制低3.81 N·m；整套架构较主从PI角误差降54.59%但峰值轴矩升15.20%。40工况开环回放ANSI C最大指令差$3.08\times 10^{-9}\text{ N}\cdot\text{m}$，桌面批处理单步均值0.4375 μs。

**关键词**：电动变桨；多电机协调控制；柔性传动；转矩重构；受约束预测分配；软件在环验证

**中图分类号**：TM614　　**文献标志码**：A

---

# Torque Reconstruction and Predictive Coordinated Control of Three-Motor Elastic Pitch Systems

ZHUANG Yunlong^1, LI Tao^1, WANG Yicun^1, XIE Weicai^1,2*, XU Zhiwei^1,2  
(1. School of Electrical and Information Engineering, Hunan Institute of Engineering, Xiangtan 411104, China; 2. Hunan Provincial Key Laboratory of Wind Turbine Generator and Its Control, Hunan Institute of Engineering, Xiangtan 411104, China)

**Abstract**: To mitigate deviations of blade-side branch shaft torques from reported capability proportions in a three-motor elastic pitch system under parameter perturbations, single-branch derating, and reporting delays, a dynamic predictive allocation method without shaft-torque sensors is proposed on a 14th-order electromechanical model. Branch torques are reconstructed from output-side angular-momentum differences; an upper active disturbance rejection loop with reference rate reduction generates the total request; and a 15 ms prediction from an 11th-order elastic model forms a strictly convex quadratic program without equal-velocity penalty, solved by a closed-form KKT solver. Over 200 blind cases, the mean proportion-deviation RMS reaches 607.46 N·m (0/200 violations), reducing errors by 14.38%–49.60% over static weighted least squares, an equal-velocity-penalized baseline, and four adapted methods, and by 3.81 N·m versus three-step MPC. The complete architecture cuts pitch-angle RMSE by 54.59% relative to master–slave PI while raising mean peak torque by 15.20%. Open-loop replay of an ANSI C implementation across 40 cases achieves a $3.08\times 10^{-9}\text{ N}\cdot\text{m}$ maximum discrepancy and 0.4375 μs desktop batch mean runtime.

**Keywords**: electric pitch control; multi-motor coordinated control; elastic transmission; torque reconstruction; constrained predictive control allocation; software-in-the-loop verification

---

## 0 引言

随海上风电叶片惯量增大，工程上已应用双电机共驱变桨轴承方案[1-2]，文献[3]分析了5～50 MW机组变桨转矩需求。当3台永磁同步电机（PMSM）经并联柔性支路共驱单叶片时，参数摄动、单支路降额及迟报易使叶根实际轴矩偏离上报能力比例。文献[4]讨论了同叶片多执行器转矩同步与多叶片角度同步。本文考察假设性三电机柔性共驱模型在能力不等或迟报时的无轴矩传感器协调控制，三驱与双驱优劣须另设等容量对照。

现有多电机协调多面向电机侧转矩或转速，如交叉耦合[5]、改进偏差耦合[6]、自抗扰（ADRC）功率平衡[7]及集群转速协同[8-9]，刚度失配时电机侧一致未必保证叶片侧按比例分担。分配与预测方法方面，静态加权最小二乘（WLS）[10]与动态控制分配（DCA）[11]用于过驱动系统；文献[12]用混合核极限学习机（HKELM）与量子遗传算法实现双电机变桨同步；文献[13]用三阶积分扰动观测器（IDO）提取扭转导数阻尼；文献[14]基于齿隙与独立传感器估计小型减速器轴矩（本文单支路折算惯量与叶片惯量比0.216，工况差异显著）；整机降载[15]与独立变桨[16]面向气动载荷层。

针对电机侧与叶片侧协调分离及无轴矩传感器问题，本文提出动态预测分配法：①建立14阶耦合模型，分析频域失配及斜投影经15 ms预测传播后的误差特性；②设计角动量差重构、共同角动量ADRC参考折减与15 ms单点预测闭式KKT分配器；③完成200组盲测、50组重载恢复及40工况ANSI C开环软件在环（SIL）验证。

---

## 1 系统模型与控制架构

### 1.1 柔性共驱模型

图1为3台PMSM经并联柔性支路共驱单叶片结构。支路$i\in\{1,2,3\}$的电机角、角速度及减速比为$\theta_i$、$\omega_i$、$N_i$；叶片角与角速度为$\beta$、$\nu=\dot{\beta}$；支路扭转变形、刚度、阻尼与实际轴矩为$\delta_i$、$k_i$、$c_i$、$\tau_i$。支路弹性本构与叶片转动平衡分别满足：

$$\begin{cases}
\delta_i = \dfrac{\theta_i}{N_i} - \beta, \quad \tau_i = k_i \delta_i + c_i \left(\dfrac{\omega_i}{N_i} - \dot{\beta}\right) \\
J_\beta \ddot{\beta} + b_\beta \dot{\beta} = \sum_{i=1}^{3} \tau_i - M_{\text{load}}(t)
\end{cases} \tag{1}$$

式中$J_\beta$、$b_\beta$为叶片惯量与阻尼，$M_{\text{load}}(t)$为外负载。下文严格区分电磁转矩$T_{\text{e},i}$（折算叶片侧$U_i^{\text{act}}=N_i T_{\text{e},i}$）、分配指令$U_i$（名义换算已实现输入$U_i^{\text{act,n}}$）及实际轴矩$\tau_i$。

![图1 三电机共驱变桨柔性传动结构](figures_kzsny/Fig1_structure.png)

**图1  三电机共驱变桨柔性传动结构**  
**Fig. 1  Structure of three-motor flexible co-driven pitch transmission**

同步坐标系下，每台电机保留$(\theta_i, \omega_i, i_{d,i}, i_{q,i})$，叶片保留$(\beta, \dot{\beta})$，构成14阶模型：

$$\begin{cases}
\dot{\theta}_i = \omega_i, \quad J_i \dot{\omega}_i = T_{\text{e},i} - \dfrac{\tau_i}{N_i} - b_i \omega_i, \quad T_{\text{e},i} = \dfrac{3}{2} p \left[\psi_i i_{q,i} + (L_{d,i} - L_{q,i}) i_{d,i} i_{q,i}\right] \\
L_{d,i} \dot{i}_{d,i} = u_{d,i} - R_{\text{s},i} i_{d,i} + p \omega_i L_{q,i} i_{q,i}, \quad L_{q,i} \dot{i}_{q,i} = u_{q,i} - R_{\text{s},i} i_{q,i} - p \omega_i (L_{d,i} i_{d,i} + \psi_i) \\
\dot{\beta} = \nu, \quad J_\beta \dot{\nu} = \sum_{i=1}^{3} \tau_i - M_{\text{load}}(t) - b_\beta \nu
\end{cases} \tag{2}$$

表1为研究假设模型名义参数。总等效惯量$J_{\text{eq}}=164800\text{ kg}\cdot\text{m}^2$，单支路折算惯量$21600\text{ kg}\cdot\text{m}^2$；名义转矩常数$K_{t,i}\approx 1.373\text{ N}\cdot\text{m/A}$（折合823.86 N·m/A），80 A基准限幅对应单支路65.91 kN·m、三支路合计197.73 kN·m。

**表1  基准模型名义参数**  
**Table 1  Nominal parameters of the benchmark model**

| 参数 | 符号 | 名义值 | 单位 |
|---|---|---:|---|
| 极对数/相电阻 | $p$/$R_{\text{s}}$ | 3/0.0314 | —/Ω |
| 电感/永磁磁链 | $L_d, L_q$/$\psi$ | 3.551, 3.723/0.3051 | mH/Wb |
| 减速比/电机惯量与摩擦 | $N_i$/$J_i, b_i$ | 600/0.06, 0.002 | —/$\text{kg}\cdot\text{m}^2$, N·m·s/rad |
| 叶片惯量与摩擦 | $J_\beta, b_\beta$ | 100000, 3000 | $\text{kg}\cdot\text{m}^2$, N·m·s/rad |
| 支路刚度与阻尼 | $k_i, c_i$ | $2.0\times 10^7$, $2.0\times 10^5$ | N·m/rad, N·m·s/rad |
| 母线电压/电流基准限幅 | $U_{\text{dc}}$/$I_{\text{ref,limit}}$ | 200/80 | V/A |

> 注：80 A为方法对照用仿真基准限幅，实机反电势与热过载额定值须另行校核。

### 1.2 分层控制架构

如图2所示，控制器按$\Delta t=1\text{ ms}$运行，仅用带噪编码器与电流测量、$\beta_{\text{ref}}$、上报能力$I_{\text{report},i}$及名义参数；真实摄动、真实限流与$\tau_i$仅用于0.1 ms步长RK4积分与离线评价。电流环令$i_d^*=0$、$i_{q,i}^*=U_i/(N_i K_{t,i})$，经本地限流、800 rad/s PI（反算增益800 s⁻¹）、解耦与$U_{\text{dc}}/\sqrt{3}$电压圆限幅驱动电机。

![图2 动态预测分配法信息流与分层控制架构](figures_kzsny/Fig2_architecture.png)

**图2  动态预测分配法信息流与分层控制架构**  
**Fig. 2  Signal flow and hierarchical architecture of the proposed method**

---

## 2 动态预测分配法

### 2.1 支路转矩重构

由电流$(i_{d,i},i_{q,i})$与名义参数得$U_i^{\text{act,n}}=\frac{3}{2} p N_i^{\text{n}}[\psi_i^{\text{n}} i_{q,i}+(L_{d,i}^{\text{n}}-L_{q,i}^{\text{n}})i_{d,i}i_{q,i}]$，令$p_i=J_i^{\text{n}} N_i \omega_i$、$f_i=U_i^{\text{act,n}}-b_i^{\text{n}} N_i \omega_i$。由式(2)，仅参数匹配且无测噪时$\tau_i=f_i-\dot{p}_i$成立（摄动残差$(U_i^{\text{act,n}}-U_i^{\text{act}})+(b_i-b_i^{\text{n}})N_i\omega_i+(J_i-J_i^{\text{n}})N_i\dot{\omega}_i$）。据此构造一阶重构器$\dot{\hat{\tau}}_i+\lambda \hat{\tau}_i=\lambda(f_i-\dot{p}_i)$，梯形平均与角动量差分得：

$$\hat{\tau}_{i,k} = a_{\text{obs}} \hat{\tau}_{i,k-1} + \frac{1 - a_{\text{obs}}}{2}(f_{i,k} + f_{i,k-1}) - \frac{1 - a_{\text{obs}}}{\Delta t}(p_{i,k} - p_{i,k-1}), \quad a_{\text{obs}} = \mathrm{e}^{-\lambda \Delta t} \tag{3}$$

首步由名义弹性关系初始化，取$\lambda=120\text{ rad/s}$（滞后约8.3 ms）。将三支路与叶片方程相加消去$\tau_i$，定义共同角动量速度$v$与总摩擦$F_{\text{fr}}$：

$$v = \frac{1}{J_{\text{eq}}}\left(J_\beta^{\text{n}} \dot{\beta} + \sum_{i=1}^{3} J_i^{\text{n}} N_i \omega_i\right), \quad F_{\text{fr}} = b_\beta^{\text{n}} \dot{\beta} + \sum_{i=1}^{3} b_i^{\text{n}} N_i \omega_i \tag{4}$$

以已实现电磁输入和驱动离散扩张状态观测器（ESO，$\omega_o=60\text{ rad/s}$），估计$z_1$与总扰动加速度$z_2$（外载估计$\hat{M}_k=-J_{\text{eq}} z_{2,k}$）：

$$e_k = v_k - z_{1,k}, \quad z_{1,k+1} = z_{1,k} + \Delta t\left(z_{2,k} + \frac{\sum_{i=1}^{3} U_{i,k}^{\text{act,n}} - F_{\text{fr},k}}{J_{\text{eq}}} + 2\omega_o e_k\right), \quad z_{2,k+1} = z_{2,k} + \Delta t\,\omega_o^2 e_k \tag{5}$$

### 2.2 抗饱和参考折减

由上报能力得$U_{\max,i,k}=N_i K_{t,i} I_{\text{report},i,k}$、$U_{\min,i,k}=-U_{\max,i,k}$，与3000 N·m/ms变化率界求交：

$$\tilde{l}_{i,k} = \max(U_{\min,i,k},\, U_{i,k-1} - \Delta U_{\max,i}\Delta t), \quad \tilde{u}_{i,k} = \min(U_{\max,i,k},\, U_{i,k-1} + \Delta U_{\max,i}\Delta t) \tag{6}$$

突发降额致$\tilde{l}_{i,k}>\tilde{u}_{i,k}$时优先保幅值界，取$l_{i,k}=u_{i,k}=\mathrm{clamp}(U_{i,k-1},U_{\min,i,k},U_{\max,i,k})$并记录放宽；否则取$l_{i,k}=\tilde{l}_{i,k}, u_{i,k}=\tilde{u}_{i,k}$。可行盒裁剪$U_{\text{req},k}$得$U_{\Sigma,k}$与$\mathcal{F}_k$；分配比例$\boldsymbol{\rho}_k$仅由上报幅值界按$U_{\text{req},k}$符号归一化（变化率盒不参与，分母为零置$\boldsymbol{\rho}_k=\mathbf{0}$）：

$$\begin{cases}
U_{\Sigma,k} = \mathrm{clamp}\!\left(U_{\text{req},k},\, \sum_{i=1}^{3} l_{i,k},\, \sum_{i=1}^{3} u_{i,k}\right), \quad \mathcal{F}_k = \left\{\boldsymbol{U}\in\mathbb{R}^3 : \boldsymbol{l}_k \le \boldsymbol{U} \le \boldsymbol{u}_k,\ \mathbf{1}_3^{\mathrm{T}}\boldsymbol{U} = U_{\Sigma,k}\right\} \\
\rho_{i,k} = \dfrac{d_{i,k}}{\sum_{m=1}^{3} d_{m,k}}\ \left(\sum_{m=1}^{3} d_{m,k} > 0\right), \quad d_{i,k} = \max(U_{\max,i,k},0)\ (U_{\text{req},k}\ge 0)\ \text{或}\ \max(-U_{\min,i,k},0)\ (U_{\text{req},k}<0)
\end{cases} \tag{7}$$

上层ADRC引入折减系数$\alpha_{g,k}\in[0,1]$抑饱和超前（$k_g=k_\beta=3.2\text{ s}^{-1}, a_{\max}=0.25\text{ rad/s}^2, v_{\max}=3^\circ/\text{s}, \omega_c=24\text{ rad/s}$）：

$$\begin{cases}
v_{g,\text{t}} = \alpha_{g,k}\,\mathrm{clamp}\!\left(\dot{\beta}_{\text{ref},k} + k_g(\beta_{\text{ref},k} - \beta_{g,k}),\, -v_{\max},\, v_{\max}\right) \\
v_{g,k+1} = v_{g,k} + \mathrm{clamp}(v_{g,\text{t}} - v_{g,k},\, -a_{\max}\Delta t,\, a_{\max}\Delta t) \\
\beta_{g,k+1} = \beta_{g,k} + \Delta t\, v_{g,k+1} + \Delta t\, k_g(1 - \alpha_{g,k})(\beta_k - \beta_{g,k}) \\
v_{\text{ref},k} = \mathrm{clamp}\!\left(v_{g,k+1} + k_\beta(\beta_{g,k+1} - \beta_k),\, -v_{\max},\, v_{\max}\right) \\
U_{\text{req},k} = J_{\text{eq}}\left[\frac{v_{g,k+1} - v_{g,k}}{\Delta t} + \omega_c(v_{\text{ref},k} - z_{1,k}) - z_{2,k}\right] + F_{\text{fr},k}
\end{cases} \tag{8}$$

分配后按总转矩缺口以$\tau_g=0.08\text{ s}$更新折减系数（式(8)回拉项取拍初值$\beta_{g,k}$）：

$$\alpha_k = \max\!\left(0,\, 1 - \frac{|U_{\text{req},k} - U_{\Sigma,k}|}{\max(|U_{\text{req},k}|,\, 100)}\right), \quad \alpha_{g,k+1} = \alpha_{g,k} + \frac{\Delta t}{\tau_g}(\alpha_k - \alpha_{g,k}) \tag{9}$$

### 2.3 单点预测分配

以广义位置$\boldsymbol{q}=[\theta_1/N_1,\theta_2/N_2,\theta_3/N_3,\beta]^{\mathrm{T}}$、速度$\dot{\boldsymbol{q}}$与电磁转矩$\boldsymbol{U}_{\text{em}}$构成11维预测状态$\hat{\boldsymbol{x}}$，电流环按800 rad/s一阶滞后近似。每步由重构轴矩反求初始支路角：

$$q_{i,k}^{(0)} = \beta_k + \frac{\hat{\tau}_{i,k} - c_i^{\text{n}}(\omega_{i,k}/N_i - \dot{\beta}_k)}{k_i^{\text{n}}} \tag{10}$$

离线预计算零阶保持常数矩阵，得终点轴矩预测：

$$\hat{\boldsymbol{\tau}}_{k+T_p|k}(\boldsymbol{U}_k) = \boldsymbol{a}_{\tau,k} + \boldsymbol{B}_\tau(T_p)\boldsymbol{U}_k, \quad \boldsymbol{a}_{\tau,k} = \boldsymbol{C}_\tau \boldsymbol{A}_d(T_p)\hat{\boldsymbol{x}}_k + \boldsymbol{C}_\tau \boldsymbol{E}_d(T_p)\hat{M}_k \tag{11}$$

为避免等速惩罚对抗降额变形速率差并减小零阶保持漂移，取$w_v=0$、$T_p=15\text{ ms}$，令$S=65909\text{ N}\cdot\text{m}$、$\boldsymbol{D}_{\rho,k}=\boldsymbol{I}_3-\boldsymbol{\rho}_k\mathbf{1}_3^{\mathrm{T}}$、$w_s=0.03, w_d=0.05, w_\tau=8$，构建标量严格凸QP：

$$\min_{\boldsymbol{U}_k \in \mathcal{F}_k} J(\boldsymbol{U}_k) = \frac{1}{2 S^2}\left[w_s\left\|\boldsymbol{U}_k - \boldsymbol{\rho}_k U_{\Sigma,k}\right\|_2^2 + w_d\left\|\boldsymbol{U}_k - \boldsymbol{U}_{k-1}\right\|_2^2 + w_\tau\left\|\boldsymbol{D}_{\rho,k}\left(\boldsymbol{a}_{\tau,k} + \boldsymbol{B}_\tau(T_p)\boldsymbol{U}_k\right)\right\|_2^2\right] \tag{12}$$

$\mathcal{F}_k$非空紧致且Hessian正定，解唯一。在线采用无动态内存闭式KKT解析器：消元$U_3$后用$2\times 2$Cramer法则求内点解，触界时遍历6面、12棱与8顶点，异常时回退100次二分投影（200组盲测0回退，最大残差$2.93\times 10^{-11}\text{ N}\cdot\text{m}$）。

### 2.4 机理分析

#### 2.4.1 频域失配

单支路名义固有频率$\omega_d=\sqrt{k/(JN^2)}=30.429\text{ rad/s}$（阻尼比0.1527），摄动下漂移至$[24.056,38.036]\text{ rad/s}$。图3(a)中刚-轻与柔-重支路复频响差模$|G_{\text{stiff}}(\mathrm{j}\omega)-G_{\text{soft}}(\mathrm{j}\omega)|$在25.162 rad/s处达3.841（纯幅值差1.940），覆盖24 rad/s外环频段，导致静态与电机侧同步法暂态失衡。

#### 2.4.2 斜投影与预测传播

记当前重构误差$\boldsymbol{e}_k=\hat{\boldsymbol{\tau}}_k-\boldsymbol{\tau}_k$。投影当刻恒有$\boldsymbol{D}_{\rho,k}\boldsymbol{\rho}_k=\mathbf{0}$，沿$\boldsymbol{\rho}_k$分量直接消去；但式(10)–(12)先经$\boldsymbol{L}$（$\Delta q_i^{(0)}=e_{i,k}/k_i^{\text{n}}$）与15 ms传播矩阵$\boldsymbol{C}_\tau\boldsymbol{A}_d(15\text{ ms})\boldsymbol{L}=0.7770\boldsymbol{I}_3-0.0416\mathbf{1}_3\mathbf{1}_3^{\mathrm{T}}$再投影，得终点泄露$\boldsymbol{D}_\rho\boldsymbol{C}_\tau\boldsymbol{A}_d(15\text{ ms})\boldsymbol{L}\boldsymbol{\rho}=-0.0416(\mathbf{1}_3-3\boldsymbol{\rho})$：等能力时严格为零，单支路降额至48 A/40 A时因叶片耦合泄露范数比为2.66%/3.40%（低于30 ms的5.39%/6.90%一半）。

图3(b)为历史批次A（30 ms、$\lambda=60\text{ rad/s}$、$N=200$）各例RMS均值：总重构1851.88、沿$\boldsymbol{\rho}$项1800.42、差模476.26 N·m（汇总平方和口径占94.35%、7.45%、交叉项−1.81%），30 ms预测将差模终点误差由880.77降至568.86 N·m（降35.41%）。最终15 ms、$\lambda=120\text{ rad/s}$配置下：主测试200例当前步总/沿$\boldsymbol{\rho}$/差模重构RMS为1098.60、1006.66、423.59 N·m；冻结后前40例（4类各10例）复核中，仅注入沿$\boldsymbol{\rho}$初值误差（1006.75 N·m）传播至15 ms投影残差均值仅14.97 N·m（最大35.01 N·m），远低于差模传播340.33 N·m，15 ms预测将终点差模误差由624.37降至465.23 N·m（降25.49%）。同40例中$\lambda$由60升至120 rad/s使差模重构降15.91%（520.88→438.00 N·m），闭环偏差降7.05%（652.65→606.62 N·m）。

#### 2.4.3 局部谱界

在18 kN·m、80 A无饱和平衡点以两种中心差分步长复算1 ms采样谱半径：$T_p=15\text{ ms}$时名义、刚-软、全软-重、全刚-轻4点依次为0.996236、0.996237、0.996509、0.996216（均$<1$）；$T_p=12\text{ ms}$时全刚-轻点升至$1.005164>1$。结合8组验证集扫描（图3(c)）锁定$(15\text{ ms},120\text{ rad/s})$。该谱界限于4点无饱和局部线性性质，不代表全局稳定。

![图3 柔性支路频域失配、斜投影分解与验证集稳定性能边界](figures_kzsny/Fig3_mechanism_and_boundary.png)

**图3  柔性支路频域失配、斜投影分解与验证集稳定性能边界**  
**Fig. 3  Branch frequency mismatch, oblique-projection decomposition, and validation boundary**

---

## 3 仿真方案

### 3.1 对比方法

在14阶对象与10 kHz电流环下评估10种主方法与3种扩展基准（后7种主方法与扩展基准共享外环与可行集）：
1. 限幅投影法（3种）：主从PI（24 rad/s）、偏差耦合（28 rad/s）、转矩均衡PI（12 rad/s），位置增益3.2 s⁻¹，指令投影至$\mathcal{F}_k$。
2. 静态WLS[10]：$w_\tau=0, w_s=0.03, w_d=0.05$。
3. 文献适配法（仅比较本研究适配实现）：文献[7]三支路ADRC交叉耦合（$K_c=3.0$）；文献[11]DCA（$\alpha=4.0, \dot{v}_{\text{ref}}=3\times 10^6\text{ N}\cdot\text{m/s}$）；文献[12]HKELM电磁预测并改用确定性高斯-牛顿QP（$w_T=1.0, w_\omega=0.8, w_{\Delta u}=0.2$）；文献[13]三阶IDO阻尼（$\omega_{\text{IDO}}=160\text{ rad/s}, k_d=0.045\text{ s}$）。
4. 含等速惩罚法$(60\text{ rad/s},30\text{ ms},w_v=0.05)$与本文动态预测分配法$(120\text{ rad/s},15\text{ ms},w_v=0)$。
5. 扩展基准（3种）：三步MPC（$N_u=3$、45次ADMM并首步投影）、三阶IDO与15 ms预测级联法、真实轴矩理想参考。

参数仅由4组训练与8组验证工况锁定，在独立盲测集（$N=200$）评估；对照批次（A～D）与独立重载恢复集（$N=50$）严格隔离分列。

### 3.2 工况与指标

参数独立均匀摄动：$J_i, c_i$为$\pm 20\%$、$k_i$为$\pm 25\%$、$b_i$为$\pm 30\%$、$R_{\text{s}}$为$\pm 10\%$、$L_d, L_q$及$U_{\text{dc}}$为$\pm 5\%$、$\psi$为$\pm 3\%$、$J_\beta$为$\pm 15\%$、$b_\beta$为$\pm 20\%$。参考0.2 s起经2.0～2.6 s五次多项式升至$2^\circ\text{～}3^\circ$；外载1.5 s阶跃至60～100 kN·m，4.3 s降至18 kN·m。200组（6 s、6000控制步）均分4类各50组：①正常（无降额、14项测噪置零）；②降额（2.0 s支路3降至40～56 A）；③重载并降额（2.70～3.25 s人为超载180 kN·m，高于名义正向容量164.77～177.95 kN·m）；④迟报并降额（延迟5～25 ms）。后三类每0.1 ms加高斯测噪（$\theta_i$取$10^{-4}\text{ rad}$、$\omega_i$取0.03 rad/s、电流0.03 A、$\beta$取$10^{-6}\text{ rad}$、$\dot{\beta}$取$5\times 10^{-5}\text{ rad/s}$，缩放0.5～1.5倍）。

叶片侧指标按0～6 s全部0.1 ms仿真点（$K=60000$，60001点）统计，离线评分比例$\rho_{i,j}^{\text{rep}}=I_{\text{report},i,j}/\max(\sum_{m=1}^{3} I_{\text{report},m,j},\varepsilon)$。因名义$N_i^{\text{n}}K_{t,i}^{\text{n}}$相等且幅值界对称，控制比例$\rho_{i,k}$（式(7)）与评分比例$\rho_{i,j}^{\text{rep}}$逐拍一致，均仅由上报限流计算，变化率界与真实限流不参与归一化（真实限流仅作用于驱动侧本地限流与越限判定）：

$$e_{\beta,\text{RMSE}} = \sqrt{\frac{1}{K+1}\sum_{j=0}^{K}\left(\beta_j - \beta_{\text{ref},j}\right)^2}, \quad e_{\text{share,RMS}} = \sqrt{\frac{1}{3(K+1)}\sum_{j=0}^{K}\sum_{i=1}^{3}\left(\tau_{i,j} - \rho_{i,j}^{\text{rep}}\sum_{l=1}^{3}\tau_{l,j}\right)^2} \tag{13}$$

复合越限判据：启动50 ms及降额10 ms宽限窗外电流超额$\ge 2\text{ A}$、转速$\ge 600\text{ r/min}$、峰值角误差$\ge 3^\circ$、末秒RMSE$\ge 0.2^\circ$、电压越界或QP回退$>0$。配对差取“本文减对照”，按200例整例非分层有放回抽样行2000次Bootstrap并线性插值取95%CI（独立复算区间需逐工况明细表），9项主比较行双侧Wilcoxon与Holm校正（3项扩展对照不计入该9项族）。

---

## 4 结果分析

### 4.1 总体性能

表2与图4给出200组盲测结果。10种主方法均0/200越限，本文最大瞬时电流超额0.308 A（低于2 A判据，非零超额），比例偏差RMS均值607.46 N·m，较静态WLS与含等速惩罚法降49.60%（200/200）和23.55%（194/200，峰值降963.0 N·m），较文献[7]、[11]、[12]、[13]法降49.27%、48.86%、26.05%（196/200）和14.38%（198/200）。

**表2  200组独立测试总体性能与配对统计（差值=动态预测分配法减对照）**  
**Table 2  Overall performance and paired statistics on 200 cases (diff = proposed minus baseline)**

| 对照方法 | 桨距角RMSE/(°) | 比例偏差RMS/(N·m) | 配对均值差/(N·m) | 95%置信区间/(N·m) | 更低例数 | 峰值均值/(kN·m) | 越限/200 |
|---|---:|---:|---:|---|---:|---:|---:|
| 限幅投影偏差耦合 | 0.1051 | 2928.33±1781.54 | −2320.87 | [−2538.72, −2111.48] | 200/200 | 58.00 | 0 |
| 限幅投影转矩均衡PI | 0.1700 | 2814.23±1297.95 | −2206.77 | [−2360.88, −2054.65] | 200/200 | 50.84 | 0 |
| 同外环静态WLS[10] | 0.0615 | 1205.34±450.59 | −597.88 | [−632.71, −563.90] | 200/200 | 57.82 | 0 |
| 文献[7]适配法 | 0.0615 | 1197.50±446.70 | −590.05 | [−624.18, −556.33] | 200/200 | 57.85 | 0 |
| 文献[11]适配法 | 0.0615 | 1187.79±439.92 | −580.33 | [−614.65, −547.32] | 200/200 | 57.93 | 0 |
| 文献[12]适配法 | 0.0615 | 821.41±354.57 | −213.96 | [−229.31, −198.61] | 196/200 | 58.53 | 0 |
| 限幅投影主从PI | 0.1354 | 799.35±336.83 | −191.89 | [−214.38, −169.17] | 176/200 | 50.15 | 0 |
| 含等速惩罚预测法 | 0.0615 | 794.60±353.03 | −187.14 | [−202.34, −171.88] | 194/200 | 58.74 | 0 |
| 文献[13]适配法 | 0.0615 | 709.45±349.47 | −101.99 | [−119.98, −89.68] | 198/200 | 57.55 | 0 |
| **动态预测分配法** | **0.0615** | **607.46±319.80** | — | — | — | **57.77** | **0** |
| 三步MPC（$N_u=3$） | 0.0615 | 611.27±321.35 | −3.81 | [−6.05, −1.59] | 120/200 | 57.74 | 0 |
| 三阶IDO级联法 | 0.0622 | 2989.93±7152.32 | −2382.48† | [−3481.50, −1397.10] | 38/200 | 62.17 | 20 |
| 真实轴矩理想参考 | 0.0615 | 467.56±347.00 | +139.89 | [+128.16, +152.22] | 1/200 | 57.41 | 0 |

> 注：表中“±”为跨200例样本标准差；9项主比较Holm校正$p<10^{-28}$（后3项扩展对照不计入该9项校正族）；同外环无越限方法角度RMSE均为0.06147°～0.06148°（本文峰值最大93.01 kN·m，主从PI为81.55 kN·m）。†三阶IDO级联法20/200越限（20转速、5兼电流，最大超额86.41 A），配对差中位数+17.88 N·m。

相对主从PI，完整架构角度RMSE降54.59%（0.1354°→0.0615°），峰值轴矩均值升15.20%（50.15→57.77 kN·m，最大93.01 kN·m），体现精度与载荷折中。较三步MPC（611.27 N·m）低3.81 N·m（约0.62%，120/200更低）。两者P95计时起点不同：本文自$\boldsymbol{H},\boldsymbol{g}$组装后计，均值0.0325 ms（最大0.0433 ms）；三步MPC含组装、Cholesky、45次ADMM及首步投影，均值0.3881 ms（最大0.4279 ms），故不推断提速倍数或效率显著性。真值参考467.56 N·m（低139.89 N·m），反映无传感器信息缺口，不承诺新观测器必达同等收益。

文献[13]三阶IDO单步差模误差（405.39 N·m）低于本文观测器（423.59 N·m），闭环偏差反高（709.45对607.46 N·m），说明单步误差与闭环协调排序并不一致，收益属整体组合方案结果。三阶IDO接入15 ms预测后出现20/200越限（正常6、降额8、重载0、迟报6），而本文与文献[13]法均0/200越限；正常组无测噪仍见失效，说明单步误差低不足以保证闭环稳定，各耦合因素仍待逐项检验。本文惯量比0.216仅反映与文献[14]小型台架的工况差异，不能排序观测器精度。

![图4 200组独立测试集10种方法跟踪与协调对比及7项主对照配对95%置信区间](figures_kzsny/Fig4_n200_comparison.png)

**图4  200组独立测试集10种方法跟踪与协调对比及7项主对照配对95%置信区间**  
**Fig. 4  Tracking versus coordination scatter for 10 methods and paired 95% CIs for seven selected baselines ($N=200$)**

### 4.2 分工况与重载响应

表3列出4类工况比例偏差RMS及正常组两侧指标。前三类均0/50缺口，距真值参考差145～196 N·m；重载组50/50缺口（积分112.71 kN·m·s、峰值87.74 kN·m、角RMSE为0.1970°），真值参考亦达1002.44 N·m，瓶颈源于饱和缺口与恢复动态。

**表3  四类工况比例偏差RMS（$N=200$）及正常工况电机侧/叶片侧指标（$N=50$）**  
**Table 3  Condition-wise deviation RMS ($N=200$) and motor-side versus blade-side metrics under normal cases ($N=50$)**

| 方法 | 四类工况比例偏差RMS/(N·m)（正常/降额/重载/迟报） | 电机侧$T_{\text{e}}$两两差RMS/(N·m) | 1.5 s转速恢复/s（未恢复） | 叶片侧两两差RMS/(N·m) |
|---|---|---:|---:|---:|
| 主从PI | 456.55/778.28/1205.48/757.08 | 0.704 | 0.837(14) | 790.76 |
| 静态WLS[10] | 857.19/1139.44/1639.21/1185.52 | 0.685 | 0.749(1) | 1484.69 |
| 文献[7]适配法 | 858.45/1130.14/1625.62/1175.80 | 1.076 | 0.745(1) | 1486.88 |
| 文献[11]适配法 | 857.19/1121.40/1606.39/1166.18 | 0.685 | 0.749(1) | 1484.69 |
| 文献[12]适配法 | 534.95/718.50/1286.55/745.66 | 1.084 | 0.543(0) | 926.55 |
| 文献[13]适配法 | 427.91/630.07/1177.11/602.71 | 1.481 | 0.552(0) | 741.16 |
| 含等速惩罚预测法 | 488.25/702.27/1262.01/725.87 | 1.220 | 0.495(0) | 845.68 |
| **动态预测分配法** | **394.59/479.00/1069.42/486.81** | **1.452** | **0.533(0)** | **683.46** |
| 三步MPC（$N_u=3$） | 392.65/487.38/1073.41/491.65 | — | — | — |
| 真实轴矩理想参考 | 198.30/334.11/1002.44/335.40 | — | — | — |

> 注：后三列为正常组（$N=50$），$T_{\text{e},i}$取自600:1输入轴，1.5 s误差带$\pm 5\text{ r/min}$（停留50 ms）。重载50组[3.25, 4.30] s窗内，角度恢复（$\pm 0.10^\circ$）上本文与静态WLS均50/50（0.517 s），主从PI为15/50（0.965 s）；转速恢复（$\pm 5\text{ r/min}$）上本文为25/50（0.932 s），静态WLS为18/50（0.947 s）。

文献[12]将双PMSM电磁转矩差缩至±12 N·m、转速恢复0.04 s，文献[7]将刚性稳态差由25降至10 N·m（仅在原试验口径内解释）。表3后三列证实电机侧与叶片侧分离：静态WLS电机侧差最小（0.685 N·m），叶片侧偏差却达857.19 N·m、1.5 s恢复0.749 s（1例未恢复，4.3 s为0.907 s）；本文通过暂态差异化电磁补偿（电机侧RMS为1.452 N·m，稳态最大差1.397 N·m、脉动0.470 N·m），将1.5 s和4.3 s恢复缩至0.533 s与0.733 s（0/50未恢复），叶片侧偏差降53.97%至394.59 N·m。

图5为典型重载算例（支路3于2.0 s降至51.357 A）。重载期$\alpha_g$降至0.40回拉$\beta_g$；本文全程偏差693.56 N·m（角RMSE为0.1669°、峰值83.91 kN·m），优于静态WLS（1263.12）、文献[12]（936.14）及文献[13]（871.60 N·m），主从PI峰值虽低（76.18 kN·m）但角RMSE劣化至0.3621°。

![图5 典型重载并降额算例时域动态响应对比](figures_kzsny/Fig5_heavyload_time_domain.png)

**图5  典型重载并降额算例时域响应对比（支路3于2.0 s降额至51.357 A）**  
**Fig. 5  Time-domain comparison under a typical heavy-load derating case (Branch 3 derated to 51.357 A at 2.0 s)**

表4给出典型降额迟报算例（支路3于2.000 s降至41.87 A、迟报8.8 ms、2.009 s首拍更新，全程偏差RMS为518.09 N·m）的逐拍核对。2.004 s真实限流已降但未上报，控制与评分比例仍均分（该类50例迟报窗内超额峰值均0 A）；2.009 s更新首拍$U_{\max,3}$降至34493.2 N·m，比例仅按上报限流切至0.3963/0.3963/0.2074而不受变化率盒影响，支路3触及变化率下界19330.9 N·m，经负向解扭（2.019 s）于2.059 s将偏差压至1289.99 N·m。

**表4  典型降额迟报算例上报更新前后逐拍核对（支路3降额至41.87 A、迟报8.8 ms）**  
**Table 4  Step-wise verification before and after delayed report update (Branch 3 derated to 41.87 A, 8.8 ms delay)**

| 时刻/s（阶段） | 支路3真/报限流/A | 支路3变化率盒/(N·m) | 比例$\boldsymbol{\rho}_k=\boldsymbol{\rho}^{\text{rep}}$ | 分配指令$U_{1,2,3}$/(N·m) | 实际轴矩$\tau_{1,2,3}$/(N·m) | 当拍偏差/(N·m) |
|---|---:|---|---|---|---|---:|
| 1.999（降额前） | 80.00/80.00 | [19148.3, 25148.3] | 0.3333, 0.3333, 0.3333 | 22219.4, 22720.1, 22076.8 | 23968.7, 23055.5, 22543.3 | 589.52 |
| 2.004（降额未报） | 41.87/80.00 | [19457.7, 25457.7] | 0.3333, 0.3333, 0.3333 | 22635.8, 22402.1, 22134.1 | 24131.7, 23194.6, 22662.6 | 607.32 |
| 2.009（更新首拍） | 41.87/41.87 | [19330.9, 25330.9] | 0.3963, 0.3963, 0.2074 | 23751.1, 24188.4, 19330.9* | 24281.3, 23323.2, 22776.8 | 5797.02 |
| 2.019（更新+10 ms） | 41.87/41.87 | [−10669.1, −4669.1] | 0.3963, 0.3963, 0.2074 | 38242.0, 40320.1, −10669.1* | 25375.7, 24502.6, 21215.7 | 4589.31 |

> 注：支路1、2真/报限流恒80.00 A；*表支路3触下界$l_3$，2.009 s处KKT等式与越界残差均为0、自由变量平稳性残差$1.39\times 10^{-17}$、下界乘子$0.3033>0$；当拍偏差按式(13)单拍值$[\sum(\tau_i-\rho_i^{\text{rep}}\sum\tau)^2/3]^{1/2}$复算；2.059 s轴矩30080.2、28012.8、13460.7 N·m，偏差1289.99 N·m。

### 4.3 消融与重载恢复

4个独立对照批次中，基础预测框架较静态分配（批次A，$N=200$）、直接转矩PI（批次B，$N=40$）、零增益抗饱和（批次C，$N=40$）及无积分前馈（批次D，$N=40$），比例偏差RMS分别降395.86、602.85、426.40和356.75 N·m（B～D批均40/40更低）。表5A（$N=12$，30 ms起点）中，仅去等速惩罚（$w_v=0$）降偏差12.50%，去式(10)初值或转矩预测劣化10.40%与296.49%。

**表5  单因素消融（$N=12$）及独立重载非对称权限恢复试验（$N=50$）**  
**Table 5  Single-factor ablations ($N=12$) and independent heavy-load recovery tests ($N=50$)**

| 试验模块与配置 | 指标1 | 指标2 | 指标3 | 峰值/(kN·m) | 越限；未恢复（角；速） |
|---|---:|---:|---:|---:|---:|
| **A. 单因素消融（训练+验证，$N=12$）** | 比例偏差/(N·m) | 相对基准/% | 角度RMSE/(°) | 均值 | 越限/12 |
| 含等速惩罚（$30\text{ ms},\lambda=60,w_v=0.05$） | 851.89 | 基准 | 0.0637 | 60.42 | 0 |
| 仅去等速惩罚（$w_v=0$） | 745.42 | −12.50 | 0.0637 | 59.80 | 0 |
| 去式(10)初值/去转矩预测（$w_\tau=0$） | 940.45/3377.64 | +10.40/+296.49 | 0.0637/0.0636 | 60.24/61.83 | 0/0 |
| 退化为同外环静态WLS[10] | 1293.27 | +51.81 | 0.0637 | 59.08 | 0 |
| **B. 独立重载权限恢复（$N=50$）** | 角度恢复/s | 转速恢复/s（例数） | 比例偏差/(N·m) | 均值/最大 | 越限；未恢复（角；速） |
| 对称基线（$\tau_{\text{down}}=0.08,\tau_{\text{up}}=0.08\text{ s}$） | 0.5304(50例) | 0.9255(25例) | 1061.15 | 87.85/95.17 | 0；0/50；25/50 |
| 快速回升（$\tau_{\text{down}}=0.08,\tau_{\text{up}}=0.03\text{ s}$） | 0.5759(50例) | 0.9333(11例) | 1084.87 | 87.85/95.17 | 0；0/50；39/50 |
| 平缓回升（$\tau_{\text{down}}=0.08,\tau_{\text{up}}=0.30\text{ s}$） | **0.5285(50例)** | **0.8889(31例)** | **1045.93** | 87.85/95.17 | 0；0/50；19/50 |
| 快降缓升（$\tau_{\text{down}}=0.04,\tau_{\text{up}}=0.30\text{ s}$） | 0.5315(50例) | 0.8802(29例) | 1045.39 | 87.85/95.17 | 0；0/50；21/50 |

> 注：B部分窗[3.25, 4.30] s（停留50 ms），误差带角度$\pm 0.10^\circ$、转速$\pm 5\text{ r/min}$；转速为已恢复例条件均值，四组角度RMSE为0.20652°、0.20827°、0.20985°、0.21017°。平缓回升减基线20000次探索性Bootstrap的95%CI：比例偏差−15.22 N·m[−19.67, −11.12]，角度RMSE为+0.00333°[+0.00256, +0.00419]（分别估计）。

冻结分配器并将式(9)拆为$\tau_{\text{down}}$与$\tau_{\text{up}}$，经3组重载选参后在独立50组重载验收（6组非重载影响0.0 N·m），与主表2分列。表5B中平缓回升（0.08/0.30 s）相对基线（0.08/0.08 s）：46/50例偏差降低（1061.15→1045.93 N·m，均差−15.22 N·m，95%CI为[−19.67, −11.12] N·m），最大超额0.320→0.300 A；转速恢复由25/50（0.9255 s）提至31/50（0.8889 s，新增6例、反向0例），共同25例提前52.75 ms；代价为50/50例角RMSE升+0.00333°（0.20652°→0.20985°，95%CI为[+0.00256, +0.00419]°）。全程轴矩峰值逐例相等（均值87.85、最大95.17 kN·m），时相归因留待补测。

### 4.4 软件在环验证

单线程MATLAB下，相对27面有效集求解，闭式KKT将纯求解均值由216.79降至9.93 μs（P95为16.4 μs），整步P95由0.4695降至0.1007 ms（240000步中11步超1 ms，最大3.5622 ms）。式(8)回拉取拍初值$\beta_{g,k}$与积分后回拉在40组闭环偏差仅差0.039 N·m（606.620对606.581 N·m），但开环回放在限幅切换处放大至9074.274 N·m（22597步超$10^{-6}\text{ N}\cdot\text{m}$）。

软件在环采用**固定输入开环逐拍回放（C指令未逐拍回灌至14阶对象）**：MATLAB记录前40例（4类各10例、共240000步）闭环轨迹的19维逐拍输入（14项测量、参考角与角速度、3路上报限流）及参考输出，独立ANSI C89程序每例重置状态逐拍递推回放。统一至拍初更新后，最大指令差降至$3.08\times 10^{-9}\text{ N}\cdot\text{m}$（RMS为$1.26\times 10^{-10}\text{ N}\cdot\text{m}$，0步超$10^{-6}\text{ N}\cdot\text{m}$），40/40通过。计时在64位Windows单线程（AMD锐龙R7-8845H，LCC-win64默认编译，未开O2/O3）下仅包裹单拍1 ms完整控制任务（含重构、ESO与参考折减ADRC、可行集、11阶15 ms预测与$(\boldsymbol{H},\boldsymbol{g})$组装及KKT求解输出$i_{q,i}^*$，不含10 kHz电流环与文件I/O）：200步预热后，25轮批处理（600万次调用首尾单对高精度计数器计时）均值0.4375 μs；逐拍计时统计240000步得均值0.4586 μs（P50/P95/P99/P99.9/最大为0.40/0.60/0.70/2.80/33.30 μs，0步超1 ms）。开环数值一致性与桌面耗时分别验证离散等效性与桌面开销，不等同于C闭环回灌仿真及嵌入式WCET认证。

---

## 5 结论

1. 摄动下极端支路复频响差模在25.16 rad/s处达3.841，覆盖24 rad/s外环频段；斜投影$\boldsymbol{D}_\rho$在投影当刻消去沿比例方向误差，经15 ms名义预测传播后等能力泄露为零、降额泄露$\le 3.40\%$（40例实测均值14.97 N·m），带宽升至120 rad/s使差模重构降15.91%。
2. 200组盲测中，动态预测分配法比例偏差RMS降至607.46±319.80 N·m（0/200越限，最大瞬时超额0.308 A），较静态WLS、含等速惩罚法及4种适配法降14.38%～49.60%，较三步MPC低3.81 N·m；完整架构较主从PI角RMSE降54.59%但峰值轴矩升15.20%。正常组证实暂态差异化电磁补偿可压低叶根偏差并加快恢复。
3. 统一离散顺序后，ANSI C固定输入开环回放（40工况、240000步）最大指令差$3.08\times 10^{-9}\text{ N}\cdot\text{m}$，桌面完整控制步批处理均值0.4375 μs（逐拍P99为0.70 μs）；独立50组重载试验中平缓回升将转速恢复由25/50提至31/50并降偏差，代价为角RMSE增0.00333°且全程峰值逐例不变。本文限于假设模型与4点局部谱界，未含齿隙、热过载及等容量双驱对照，后续开展嵌入式WCET与独立轴矩台架验证。

---

## 参考文献

[1] 王世均, 吕彬, 刘亚林, 等. 双驱变桨技术在海上风电变桨中的应用[J]. 船舶工程, 2019, 41(S1): 288-290, 294.
[2] 杨忾, 李雨蒙. 双驱电动变桨系统关键技术研究[J]. 电工技术, 2023(4): 27-29, 40.
[3] JEONG M, LOTH E, QIN C, et al. Operational pitch actuation dynamics for offshore wind turbines ranging from 5 to 50 MW[J]. Wind Energy, 2025, 28(2): e2975.
[4] GAMBIER A. Synchronised control of multiple actuators of wind turbines[J]. Actuators, 2025, 14(6): 264.
[5] 耿强, 单长帅, 刘涛, 等. 双电机刚性齿轮传动系统转矩均衡控制[J]. 电工技术学报, 2017, 32(15): 17-26.
[6] 耿强, 王少炜, 周湛清, 等. 改进型偏差耦合多电机转速同步控制[J]. 电工技术学报, 2019, 34(3): 474-482.
[7] 贺虎成, 谭阜琛, 刘博涛, 等. 刚性联接双电机系统功率平衡控制策略[J]. 电机与控制学报, 2024, 28(2): 162-173.
[8] 侯利民, 赵世杰, 兰骁儒, 等. 基于多智能体系统一致性的多永磁同步电机转速协同控制方法[J]. 中国电机工程学报, 2025, 45(10): 4034-4045.
[9] 张立广, 郭伊乔, 李妍, 等. 基于自抗扰与自适应偏差耦合的多电机协同控制策略[J]. 电机与控制应用, 2026, 53(7): 744-753.
[10] ENENAKPOGBE E, WHIDBORNE J F, LU L. Full envelope control of over-actuated fixed-wing vectored thrust eVTOL[J]. Aerospace, 2024, 11(12): 979.
[11] JING H, MA K, JIANG Y. Constrained dynamic control allocation considering frequency characteristics of actuators[C]//Proceedings of the 42nd Chinese Control Conference (CCC). Tianjin: IEEE, 2023: 3602-3607.
[12] 马炳图, 杜钦君, 张婷, 等. 数据驱动的风电机组变桨系统双电机同步驱动控制[J]. 电子测量与仪器学报, 2025, 39(9): 202-214.
[13] KAHSAY A H, DERUGO P, SHIKATA K, et al. Robust control of an electrical drive with a flexible joint using PI controllers based on torsional torque derivative feedback[J]. Energies, 2026, 19(1): 32.
[14] KIUICHI M, FUJIMOTO Y, TSUJI T. Axial torque estimation based on backlash detection for reduction gear using encoder information[J]. Advanced Robotics, 2025, 39(10): 566-577.
[15] 韩耀振, 李淑祯, 杜翠齐, 等. 载荷优化的海上漂浮式风电机组二阶滑模变桨控制[J]. 太阳能学报, 2023, 44(1): 313-319.
[16] 刘颖明, 焦一飞, 王晓东, 等. 基于改进麻雀搜索算法的独立变桨主动阻尼控制参数优化[J]. 太阳能学报, 2026, 47(1): 432-440.
