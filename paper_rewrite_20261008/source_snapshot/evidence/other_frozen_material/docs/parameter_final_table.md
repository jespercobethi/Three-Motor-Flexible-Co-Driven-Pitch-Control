# 最终参数与假设表（S5R/S6/Phase94/95/96 共用研究版本）

日期：2026-10-02。本表对应 `synthetic_pitch_v1` 假设对象与正式/补充样本，**不是**实测机型参数表。无法补证项继续标为研究假设，不得用调参冒充参数辨识。

## 1. 电机与电气（来自原论文/旧工程，部分歧义保留）

|符号|数值|单位|来源|级别|说明|
|---|---:|---|---|---|---|
|Pn|22|kW|原论文第2章|document|电机额定，非风机 MW|
|n_rated|1160|rpm|原论文表3-3|document|需核电压可行域|
|p|3|—|原工程|consistent|极对数|
|Rs|0.0313903|Ω|表3-2|document|相电阻|
|Xd, Xq|1.29424, 1.35672|Ω|表3-2|document|需统一运行点约定|
|Ld, Lq|X/(2π·58)|H|legacy 推导|derived_conditional|**假设**额定频率下电抗|
|Eline|136.189|V 未标 RMS/峰值|表3-3 标注“最大线感应电势(W)”|ambiguous|**未闭合**|
|ψf|Eline·√(2/3)/(2π·58)|Wb|legacy 换算|ambiguous_derived|**假设**线量 RMS|
|Kt|1.5·p·ψf|Nm/A(dq峰)|dq 转矩方程|conditional|依赖 ψ 换算|
|In_RMS|128.29|A_RMS|图3-13 文字|document|图注峰值约 181.5 A|
|Imax_legacy|256.58|A_dq_peak|旧代码 2×128.29|legacy_assumption|S1 数值保留，热能力未证|
|Udc|200|V|legacy|assumption|研究母线|
|I_ref_limit|80|A_dq_peak|研究筛查|assumption|**非**热额定|

## 2. 机械与传动（S2 起声明的研究假设）

|符号|数值|单位|级别|说明|
|---|---:|---|---|---|
|N|600|—|assumption|减速比，固定|
|J_motor|0.06|kg·m²|calibrated_assumption|按期望转速跌落标定，非辨识|
|J_β|1.0e5|kg·m²|assumption|不含电机反射惯量|
|k|2.0e7|Nm/rad|assumption|三支路同值标称|
|c|2.0e5|Nm·s/rad|assumption|粘性|
|b_β|3000|Nm·s/rad|assumption|叶片轴粘性|
|名义总惯量|164800|kg·m²|derived|Jβ+ΣJ_i N²|

## 3. 正式/补充样本扰动（非制造公差）

- 独立均匀：J±20%、k±25%、c±20%、b±30%、Rs±10%、Ld/Lq±5%、ψ±3%
- 共同：Jβ±15%、bβ±20%、母线±5%；N 固定
- 四类各 50（N=200）：正常 / 第三支路降额 50–70% / 180 kNm 短时高需求 / 迟报 5–25 ms
- Phase94/95：同分布声明，**新种子** 941xxx / 951xxx

## 4. 电流与电压约定（控制与对象）

- 幅值不变 dq：电流为**相峰值**；瞬时电功率 1.5 Σ(ud id + uq iq)
- 真实能力=本地 iq 参考限幅；实际 dq 状态不裁剪
- 软件门槛：降额后 10 ms 窗外超限 <2 A；启动窗 50 ms；速度 <600 rpm；峰角差 <3°；末秒 RMSE <0.2°
- 电压：实际施加 dq 圆（SVPWM 线性调制，Vdc/√3）；非过调制模型
- **未闭合**：反电势线/相 RMS/峰值、Kt 热与过载倍数、真实风机气弹载荷

## 5. 控制器冻结增益（不得用 coord.defaults 代替）

|方法|关键参数|
|---|---|
|static/dynamic_capacity_ladrc|common_wc=24, wo=60, position_gain=3.2|
|observer_torque_pi_v1|Kp=0.05, Ki=3, Kaw=60（Phase94 下界）|
|observer_torque_pi_v2_ext|Kp=0, Ki=0, Kaw=60（历史零转矩误差增益；**保留回算记忆**）|

|capacity_feedforward_v3|无分配积分/回算；每拍ρ前馈可行投影，仅前一指令用于slew（Phase96）|

## 6. 论文使用规则

1. 表注必须写“研究假设 / 来源未闭合”。
2. 不得声称制造公差、实测辨识、整机额定能力。
3. 电气峰值/RMS 歧义在局限中单列。
4. 无法补证参数保持 UNRESOLVED/assumption，不填假值。


