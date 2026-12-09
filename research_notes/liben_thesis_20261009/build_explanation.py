from pathlib import Path
import hashlib
import json
import math
import re

ROOT = Path(__file__).resolve().parent
SOURCE = Path(r'D:\论文下载\文献\2026.6.7-李奔-海上大型风机双驱电动变桨系统研究-最终修改.doc')

intro = r'''# 李奔海上大型风机双驱电动变桨系统论文详细讲解

这份讲解对应你提供的李奔硕士论文《海上大型风机双驱电动变桨系统研究》，落款为2026年6月。已阅读摘要、正文、结论展望和参考文献，并核对主要公式、参数截图与结果曲线。下文的页码优先使用论文印刷的正文页码；只读转换PDF共93页，正文第1页是PDF第15页。

这篇论文做的是两部分相连的研究：先设计一台22 kW变桨用永磁同步电机并进行电磁仿真，再研究多台电机的抗扰和转速同步控制。最准确的成果边界是电机设计方案与软件仿真验证。作者在正文71—72页明确说明，尚未在实际双驱变桨台架或风机整机验证，且主要研究的是电机转速同步。

## 先把研究对象和几个容易混淆的量分清

双驱变桨指两台电机经各自传动支路共同驱动同一片叶片绕自身轴线转动。它不是风机的两台发电机，也不是分别控制两片叶片。第4章扩展为三电机，也不是证明风机三片叶片之间的独立变桨控制。

叶片转动改变桨距角β，从而改变吸收风能的能力。论文正文4页用下面两式解释背景：

`Pwind = (1/2) ρ A V³ Cp(λ,β)`

`Cp = (0.44−0.0167β) sin[π(λ−3)/(15−0.3β)] − 0.00184(λ−3)β`

ρ为空气密度，A为风轮扫掠面积，V为风速，λ为叶尖速比，Cp为风能利用系数。这是背景机理与经验表达式，适用范围和角度单位不能脱离原式来源随意推广；第4章没有用它构造完整的风机气动—传动—变桨闭环，也没有输出风机功率曲线。贝茨极限约59%指从风中提取能量的理论上限，与电机电能转机械能的95.36%效率是两个不同分母、不同环节的量。

| 容易混淆的量 | 这里应该怎样理解 |
|---|---|
| 风机10—15 MW与电机22 kW | 前者是整台风机发电容量的背景，后者是变桨执行电机的机械额定功率 |
| 电机1160/1200 r/min与叶片变桨速度 | 电机轴与叶片变桨轴之间还有减速器/齿圈，不能把电机转速直接当桨距角变化率 |
| 桨距角β与RMxprt转矩角44.67° | β是叶片的机械姿态；转矩角描述电机磁场/电磁运行点，二者不是同一个角 |
| 转速跟踪误差与同步误差 | 跟踪误差是每台电机偏离1200多少；同步误差是电机之间差多少。两台都降到1100可以同步得很好，却仍有100的跟踪误差 |
| 电机电磁转矩与叶片支路输出转矩 | 中间经过减速器、损耗、弹性、间隙等，不能不建传动模型就等同 |
| 峰值、有效值与峰峰值 | 正弦电流RMS=峰值/√2；齿槽单侧峰值7.5与峰峰值约15是不同口径 |
| 设计值、软件输入、仿真输出与实测值 | 本文主要给前三种；没有提交样机试验数据。截图和表不一致时分别保留，不能擅自选一组当最终真值 |

## 他实际完成了哪些工作

1. 整理变桨、电机和多机同步控制文献，解释双驱需求。第1章的产业统计和厂商能力是背景材料，不能算他的实验成果。
2. 选择22 kW、1160 r/min、135 V、180 N·m等设计指标，确定36槽6极、梨形槽、双层短距绕组、内置V型磁钢等结构，并给出主要尺寸和材料。
3. 在Ansys RMxprt输入结构与材料，计算额定点、效率、损耗、磁路及扫角特性；导出Maxwell 2D，查看磁密、磁力线、反电势、电流、转矩和齿槽转矩。
4. 建立PMSM简化dq模型，采用id*=0矢量控制，把速度环PI替换为一阶非线性ADRC，电流环保留PI。
5. 设计以全局平均转速为参考的同步补偿环节，和各单机ADRC结合。
6. 做单机PI/ADRC、双机对称扰动、双机单侧扰动以及三机单侧扰动的Simulink比较。没有提交独立电机样机、共叶片机电台架、故障降级或整机寿命试验。

```mermaid
flowchart LR
    A[变桨执行电机指标] --> B[22 kW PMSM尺寸与材料设计]
    B --> C[RMxprt额定点与磁路计算]
    C --> D[Maxwell 2D磁场与波形校核]
    B --> E[简化PMSM控制模型]
    E --> F[单机ADRC速度环与PI电流环]
    F --> G[平均速度同步补偿]
    G --> H[双机与三机Simulink场景]
```

## 数据应该怎样读

下面的逐项讲解保留设计表2-1至2-5、软件设置图3-2至3-8、RMxprt输出图3-9至3-10、汇总表3-1至3-3、结果图3-11至3-27及第4章全部仿真场景。所有软件截图和表格仍分组记录，以免把不同版本/工况的数据混成一套。

对百分比的核验只说明算术关系成立。例如`(150−50)/150=66.67%`，不说明原始速度数组确实给出150和50。没有原始数组时，正文数值称为“作者报告值”，图片估读称为“读图近似”，本讲解的计算称为“复算/条件性推算”。

一个特别重要的例子是额定点的能量账：输入23052.7 W，输出21984 W，机械损耗130 W、铁耗147.7 W、铜耗790.919 W；三类损耗合计1068.619 W，和输入减输出1068.7 W基本一致。效率约95.364%，较95%设计目标高0.364个百分点。铜耗约占列出的总损耗74%，但这仍是软件额定点，不能替代热安全和长期效率试验。

## 第2章和第3章的完整逐项讲解

'''

innovation = r'''

## 最后怎样评价他的创新点

应把工程工作量、方案改进和基础方法原创分开判断。下面是根据全文证据及有限的外部原文核对作出的判断，不是完整专利新颖性检索，也不是对作者诚信的判决。

| 作者的工作/主张 | 可以认可的贡献 | 需要限制的说法 |
|---|---|---|
| 面向海上变桨设计22 kW PMSM | 给出了具体尺寸、材料、绕组与磁体方案，并做软件校核，是实在的工程设计工作 | 36槽6极、V型磁体、短距绕组等均属于已有技术；没有新拓扑论证、统一约束下方案对照或数值优化，不能仅因95.36%效率称原创拓扑或全局最优设计 |
| 在速度环应用ADRC | 把扰动估计/补偿用于本文电机控制，结合电流PI和仿真，是应用与实现贡献 | ADRC本身并非本文发明。韩京清早已有系统阐述，见[2009年原论文](https://ieeexplore.ieee.org/document/4796887/)；本文也引用其2002/2007研究。没有PI整定信息，不能把选定PI的结果推广为所有PI的固有性能 |
| 用全局平均转速改写同步误差 | 统一误差计算与软件实现；直接两两实现可聚合成线性计算量，利于扩展 | 等权时严格有Σ(ωj−ωi)=n(ωav−ωi)，是既有两两偏差的聚合/重参数化；传统Ji/Jj权重也能用两个全局和实现O(n)。不能把平均形式说成全新同步原理 |
| 把单机ADRC与平均偏差同步补偿组合 | 单机处理自身扰动、同步层处理电机间差异，组合逻辑清楚；特定仿真中显示可行 | 没有直接比较“传统偏差耦合+同一ADRC”，不能证明新的补偿结构优于传统偏差耦合，也不能分离拓扑、增益、限幅和整定的影响 |
| 扩展到三台电机 | 已展示三机非对称惯量/单侧负载仿真，属于扩展可行性证据 | 没有三机基线比较或机械共叶片模型；双机改三机这个动作本身已在此论文完成，不能再单独当新的强创新 |

较早的多机研究已使用平均转速参与改进偏差耦合指标，例如[Hao与Zhao的2023年PLOS ONE原文](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0292913)在方法部分引入含平均转速的综合评价指标。该文具体指标与本文简单算术均速并不因此被认定完全相同；它支持的是“平均速度参与同步评价已有先例”。是否存在更具体的结构增量，还需逐式比较本文引用[88]周成龙2022年学位论文和[89]王少炜2018年学位论文的全文。

综合定位：他的贡献以专用电机工程设计、抗扰与同步控制的组合应用、以及双/三机仿真展示为主。现有证据不足以把它定位为全新的ADRC理论、全新的共叶片力矩均衡原理、或已工程验证的完整双驱变桨系统。

## 需要优先记住的原文差异

| 页码/对象 | 原文呈现 | 读者应该保留的判断 |
|---|---|---|
| 正文30、35页气隙 | 表写1 mm，几何210−208.4给径向0.8 mm | 两套参数没有说明最终版本 |
| 正文34、35页绕组 | 文字每槽导体3，截图16，支路数另为3 | 不能把并联支路与每槽导体混淆；后者16得到的线负荷可与输出核对 |
| 正文36、38页空载输出 | 图3-9与表3-2的磁密等有差别 | 不是自动确认两者来自同一组工况 |
| 正文38、45页反电势 | RMxprt线峰136.189 V，Maxwell线峰273.0342 V | 相/线、接法、工况或版本需核对；表中W单位还应改V |
| 正文46、47页负载转矩 | 文字约180；图稳态约200、全时窗图例avg202.7015 | 稳态均值与全时窗均值要分开，当前文字与图不能直接吻合 |
| 正文47页电流 | 正弦峰值210 A、RMS121 A | 若为同一正弦量，RMS应148.49 A；接法/定义未说明 |
| 正文47页齿槽比例 | 7.5/180=4.16% | 单峰口径，峰峰口径约8.33%；不据此直接保证20年寿命 |
| 正文50—57页模型 | 坐标标度、Park方向、机械/电角速度与状态符号混用 | 学习物理思路可以，照抄方程复建代码需要先统一定义。标准等幅值PMSM转矩可参照[MathWorks官方模型公式](https://www.mathworks.com/help/mcb/ref/pmsmtorqueestimator.html) |
| 摘要、正文59—62、71页复杂度 | n(n−1)、O(n²)，又写指数增长 | n(n−1)是平方增长，不是指数增长；计算实现优化与控制原理新增需分开 |
| 正文58页图4-6 | 文字ADRC跌落更小、恢复缩短50%；图中蓝线ADRC的扰动最低转速更低 | 文本与图不完全一致；不能将50%当独立验证结果 |
| 正文63 vs71—72页 | 一处称验证转矩均衡/位置同步，展望明确只研究转速同步 | 以实际展示输出及作者展望界定完成范围 |

第1章还给出1136 GW、83.2 GW、中国累计占比46%、新增海上约50%，以及海外机型1 ms通信、SIL3、轴承寿命提高20%以上等背景说法。这些都不是本文数据。若复用到自己的论文，需回到当年统计或厂商直接资料核实年份、分母、认证对象与试验依据，不能将本文转引当作自己的实测结果。关于“全球海上年均增长超过20%”，[GWEC 2025海上报告的介绍](https://tethys.pnnl.gov/publications/global-offshore-wind-report-2025)给的是过去十年年均约10%；该口径下与本文说法不同。83.2 GW则是2024年底累计容量，不能当2026年最新值。

## 对你理解三电机共同叶片研究的直接启发

从本文可以学习两层控制思路和对照场景：每台电机先抗扰，系统再协调速度；先分开比较PI/ADRC，再比较无同步补偿/有同步补偿，并人为设置惯量差异与单侧负载。

但共同驱动一片叶片时，转速接近不意味着每个齿轮支路承担相同力矩。刚性连接甚至可以让速度天然相同，而力矩很不均；弹性和齿隙又会引入内部力、啮合冲击与扭振。因此，要从本文走到更强的共同叶片研究，需要解释真实的传动支路、叶片角度和输出力矩，而不能把漂亮的速度曲线直接当载荷均衡、整机容错或寿命证明。这里没有把你项目过去的实验结果用于给这篇论文背书。

## 阅读与验证范围

本讲解完成的是全文解释、截图/表/公式核对和确定性算术检查。没有运行作者的Ansys工程或Simulink模型，原文件也未提供这些工程及原始数组。对方法优劣、新颖性和工程可用性的判断均限定在当前证据内。

详细来源为你提供的.doc，工作副本的转换、正文提取及关键页面渲染用于阅读。原始文件SHA256与复算结果保存在同目录verification.json。原.doc没有修改。
'''


def shift_headings(text, shift=1):
    return re.sub(r'^(#{1,5}) ', lambda m: '#' * (len(m.group(1)) + shift) + ' ', text, flags=re.M)

motor = (ROOT / 'motor_check.md').read_text(encoding='utf-8')
control = (ROOT / 'control_check.md').read_text(encoding='utf-8')
# Remove machine-oriented frontmatter/provenance paragraphs from the reading guide;
# retain all substantive explanatory sections and locators.
motor = motor[motor.index('## 1. 他在这两章实际做了什么'):]
control = control[control.index('## 1. 他在第4章究竟做了什么'):]
control = control.replace('第4章只有表4-1，没有控制器数值参数表4-2/4-3。', '第4章未列出控制器数值参数表。')
control = control.replace('全文未找到“小于1 rpm”的报告。', '')
control = control.replace('仅凭宽纵轴静态图，不宜加写未报告的小于1 r/min稳态精度。', '宽纵轴静态图也不足以确认很小的稳态误差。')
body = intro + shift_headings(motor) + '\n\n## 第4章的完整方法与数据讲解\n\n' + shift_headings(control) + innovation
(ROOT / '李奔论文_全部数据与方法详细讲解.md').write_text(body, encoding='utf-8')

values = {
    'nominal_electrical_frequency_hz': 3 * 1160 / 60,
    'nominal_mechanical_speed_rad_s': 2 * math.pi * 1160 / 60,
    'power_at_180Nm_1160rpm_W': 180 * 2 * math.pi * 1160 / 60,
    'rated_torque_from_21984W_Nm': 21984 / (2 * math.pi * 1160 / 60),
    'efficiency_from_displayed_power_percent': 21984 / 23052.7 * 100,
    'listed_losses_sum_W': 130 + 147.7 + 790.919,
    'power_balance_loss_W': 23052.7 - 21984,
    'copper_loss_fraction_percent': 790.919 / (130 + 147.7 + 790.919) * 100,
    'material_mass_sum_kg': 9.41257 + 3.07692 + 44.7609 + 36.1126,
    'power_per_listed_material_mass_kW_kg': 22 / 93.363,
    'magnet_mass_fraction_percent': 3.07692 / 93.363 * 100,
    'stator_rotor_steel_mass_ratio': 44.7609 / 36.1126,
    'distribution_factor': math.sin(math.radians(30)) / (2 * math.sin(math.radians(15))),
    'pitch_factor': math.sin(5 / 6 * math.pi / 2),
    'winding_factor': math.sin(math.radians(30)) / (2 * math.sin(math.radians(15))) * math.sin(5 / 6 * math.pi / 2),
    'geometry_radial_airgap_mm': (210 - 208.4) / 2,
    'copper_loss_from_RMS_phase_A_W': 3 * 91.6457**2 * .0313903,
    'sinusoid_RMS_for_181_5A_peak_A': 181.5 / math.sqrt(2),
    'sinusoid_RMS_for_210A_peak_A': 210 / math.sqrt(2),
    'cogging_single_peak_rated_percent': 7.5 / 180 * 100,
    'cogging_peak_to_peak_rated_percent': 15 / 180 * 100,
    'peak_sweep_power_ratio': 117893 / 21984,
    'load_step_20Nm_rated_percent': 20 / 180 * 100,
    'load_step_15Nm_rated_percent': 15 / 180 * 100,
    'control_reference_above_rated_percent': (1200 - 1160) / 1160 * 100,
    'startup_sync_reduction_250_to_150_percent': (250 - 150) / 250 * 100,
    'startup_sync_reduction_250_to_120_percent': (250 - 120) / 250 * 100,
    'startup_sync_reduction_150_to_120_percent': (150 - 120) / 150 * 100,
    'load_sync_reduction_120_to_100_percent': (120 - 100) / 120 * 100,
    'load_sync_reduction_120_to_50_percent': (120 - 50) / 120 * 100,
    'load_sync_reduction_100_to_50_percent': (100 - 50) / 100 * 100,
    'asymmetric_sync_reduction_150_to_50_percent': (150 - 50) / 150 * 100,
}
assert abs(values['nominal_electrical_frequency_hz'] - 58) < 1e-12
assert abs(values['winding_factor'] - .933013) < 1e-6
assert abs(values['listed_losses_sum_W'] - 1068.62) < .01
assert abs(values['material_mass_sum_kg'] - 93.363) < .0001
assert abs(values['copper_loss_from_RMS_phase_A_W'] - 790.919) < .1

receipt = {
    'review_date': '2026-10-09',
    'source_file': str(SOURCE),
    'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    'scope': 'Full paper reading, visual checks, arithmetic verification; no author model/code rerun',
    'printed_body_pages': 79,
    'converted_pdf_pages': 93,
    'printed_page_to_pdf_offset': 14,
    'calculations': values,
    'full_explanation_path': str(ROOT / '李奔论文_全部数据与方法详细讲解.md'),
}
(ROOT / 'verification.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps({'guide_characters': len(body), 'calculations': values}, ensure_ascii=False, indent=2))
