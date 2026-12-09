from __future__ import annotations
import collections
import csv
import difflib
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
from zipfile import ZipFile, ZIP_DEFLATED
from docx import Document
from lxml import etree

ROOT = Path('D:/Three motors journal')
OUT = ROOT/'docs/研究接续_20261022'
FINAL = ROOT/'paper/template_format_20261013/电工技术学报模板版/终稿'
PAPER_NAME = '三电机共驱叶片变桨协调控制仿真研究_电工技术学报_终稿_20261021.docx'
PACKAGE = FINAL/'终稿与可复现程序_20261021.zip'
SESSION = Path('C:/Users/xuan1/.codex/sessions/2026/10/14/rollout-2026-10-14T13-14-05-01a1389e-1187-7ca3-9e98-fe9fe2c5ed28.jsonl')
DATE = '2026-10-22'


def sha(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def write(name, value):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(value,encoding='utf-8')
    return p


def json_write(name,value):
    return write(name,json.dumps(value,ensure_ascii=False,indent=2))


def snapshot_versions():
    current=FINAL/PAPER_NAME
    before_sha=sha(current)
    copy=OUT/'输入快照/当前工作稿_20261022.docx'
    copy.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(current,copy)
    with ZipFile(PACKAGE) as z:
        archived=z.read('终稿/'+PAPER_NAME)
    baseline=OUT/'输入快照/已核验封存稿_20261021.docx';baseline.write_bytes(archived)
    old=Document(io.BytesIO(archived));new=Document(copy)
    txt=lambda d:[''.join(p._p.xpath('.//w:t/text()')) for p in d.paragraphs]
    a,b=txt(old),txt(new);changes=[]
    for tag,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes():
        if tag!='equal':changes.append({'type':tag,'archived_paragraphs':[i+1,j],
            'current_paragraphs':[k+1,l],'archived_text':a[i:j],'current_text':b[k:l]})
    ole=etree.XPath('.//o:OLEObject',namespaces={'o':'urn:schemas-microsoft-com:office:office'})
    def info(d):
        return {'paragraphs':len(d.paragraphs),'OMML':len(d._element.xpath('.//m:oMath')),
                'OLE':len(ole(d._element)),'OLE_ProgID':dict(collections.Counter(e.get('ProgID') for e in ole(d._element))),
                'tables':len(d.tables),'inline_figures':len(d.inline_shapes),'sections':len(d.sections)}
    figures=[]
    for i,(x,y) in enumerate(zip(old.inline_shapes,new.inline_shapes),1):
        def blob(d,s):return d.part.related_parts[s._inline.graphic.graphicData.pic.blipFill.blip.embed].blob
        figures.append({'number':i,'image_bytes_identical':hashlib.sha256(blob(old,x)).hexdigest()==hashlib.sha256(blob(new,y)).hexdigest(),
                        'archived_cm':[x.width/360000,x.height/360000],'current_cm':[y.width/360000,y.height/360000]})
    result={'current_source':str(current),'current_sha256':before_sha,'current_snapshot':str(copy.relative_to(OUT)),
            'current_structure':info(new),'archived_sha256':hashlib.sha256(archived).hexdigest(),
            'archived_snapshot':str(baseline.relative_to(OUT)),'archived_structure':info(old),
            'archive_package_sha256':sha(PACKAGE),'plain_text_diff':changes,'figures':figures,
            'scope':'Read-only structural and visible-text comparison. Current OLE internals and current pagination were not re-audited.'}
    assert sha(current)==before_sha==sha(copy)
    json_write('核验/当前工作稿与封存稿差异.json',result)
    shutil.copy2(FINAL/'核验记录/最终交付核验.json',OUT/'核验/20261021封存交付核验.json')
    return result


def export_conversation():
    messages=[];seen=set();skipped=collections.Counter()
    with SESSION.open(encoding='utf-8') as f:
        for line in f:
            try:r=json.loads(line)
            except ValueError:continue
            if r.get('type')!='response_item':continue
            p=r.get('payload',{})
            if p.get('type')!='message':continue
            role=p.get('role')
            if role=='assistant' and p.get('phase') not in ('final','final_answer'):continue
            if role not in ('user','assistant'):continue
            chunks=[c.get('text','') for c in p.get('content',[]) if isinstance(c,dict) and c.get('type') in ('text','input_text','output_text')]
            body='\n'.join(chunks).strip()
            if not body:continue
            if role=='user' and body.startswith(('<environment_context>','<external_codex_apps_open_page>')):
                skipped['environment_metadata']+=1;continue
            body=re.sub(r'<oai-mem-citation>.*?</oai-mem-citation>','',body,flags=re.S).strip()
            key=p.get('id') or (r.get('timestamp'),role,body)
            if key in seen:continue
            seen.add(key)
            messages.append({'timestamp':r.get('timestamp'),'role':role,'text':body})
    text=['# 本次对话可见文本摘录','',
          '导出范围：本地会话记录中的用户文字及助手最终答复。图片、附件二进制、系统与开发者消息、内部推理、工具调用和工具输出不在本摘录内。自动环境元数据已略去。',
          '这些文字是历史资料；后发用户决定优先。旧答复中的“完成”“通过”需结合当时文件与哈希理解，不能替代当前文件核验。新对话先读交接摘要，需要追溯时再检索本文件。','']
    for i,m in enumerate(messages,1):
        text += [f"## M{i:03d} {'用户' if m['role']=='user' else '助手最终答复'} {m['timestamp'] or ''}",'',m['text'],'']
    write('本次对话可见文本摘录.md','\n'.join(text))
    report={'source_session_id':'01a1389e-1187-7ca3-9e98-fe9fe2c5ed28','records':len(messages),
            'roles':dict(collections.Counter(m['role'] for m in messages)),'first_timestamp':messages[0]['timestamp'] if messages else None,
            'last_timestamp':messages[-1]['timestamp'] if messages else None,'excluded':dict(skipped),
            'exported_content':'user text plus assistant final only','raw_session_included':False}
    json_write('核验/对话导出范围.json',report)
    return report


def inventory():
    excluded={'node_modules','__pycache__','.git','figure_vendor','plot_runtime','vendor','.venv'}
    groups=collections.defaultdict(lambda:{'files':0,'bytes':0,'extensions':collections.Counter()})
    outpath=OUT/'项目文件元数据索引.csv'
    count=0
    with outpath.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f);writer.writerow(['relative_path','bytes','mtime_unix'])
        for directory,dirs,files in os.walk(ROOT):
            here=Path(directory)
            dirs[:]=[d for d in dirs if d not in excluded and (here/d).resolve()!=OUT.resolve()]
            for name in files:
                p=here/name
                try:stat=p.stat()
                except OSError:continue
                rel=p.relative_to(ROOT);top=rel.parts[0] if len(rel.parts)>1 else '(root)'
                writer.writerow([str(rel).replace('\\','/'),stat.st_size,stat.st_mtime]);count+=1
                g=groups[top];g['files']+=1;g['bytes']+=stat.st_size;g['extensions'][p.suffix.lower()]+=1
    result={'scope':'Filesystem metadata only, not a claim of reading every file or validating all MAT trajectories.',
            'excluded_directory_names':sorted(excluded),'self_handoff_directory_excluded':True,'files':count,
            'top_directories':{k:{**v,'extensions':dict(v['extensions'])} for k,v in sorted(groups.items())}}
    runs={
        'N200':'s6_formal_20261008_153032_765',
        'PI40':'s6_observer_pi_full_20261008_171009_307',
        'PI_low_grid':'s95_pi_lowerbound_full_20261008_174230_216',
        'pureFF40':'s96_pure_feedforward_full_20261008_180609_532'}
    result['frozen_runs']={}
    for label,name in runs.items():
        p=ROOT/'results'/name
        mats=list(p.glob('*.mat'));metrics=p/'paired_metrics.csv'
        with metrics.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
        result['frozen_runs'][label]={'path':str(p),'top_level_MAT_files':len(mats),
            'test_s_MAT_files':len(list(p.glob('test_s*.mat'))),'paired_CSV_rows':len(rows),
            'unique_cases':len({r['case_id'] for r in rows}),'method_ids':sorted({r['method_id'] for r in rows}),
            'paired_metrics_sha256':sha(metrics),'bundle_paths':[str(x) for x in p.glob('*/jobs.mat')]}
    json_write('项目结构与实验目录核验.json',result)
    return result


START_PROMPT = r'''我继续研究三电机共驱叶片变桨项目。项目根目录为：
D:/Three motors journal

请先读取：
1. D:/Three motors journal/新对话开始这里.md
2. D:/Three motors journal/docs/研究接续_20261022/本次对话与项目交接.md
3. D:/Three motors journal/docs/研究接续_20261022/后续研究方案与候选创新点.md
4. D:/Three motors journal/docs/研究接续_20261022/项目读取清单.md
5. 按读取清单核对当前工作稿、封存稿、冻结配置、关键MATLAB函数和原始CSV；需要追溯作者决定时再检索“本次对话可见文本摘录.md”。

当前工作稿与2026年10月21日封存稿已有差异：当前文件包含228个OMML公式和20个MathType OLE对象，删去了13段图表注释，并缩小了图6；请以现场读取及哈希为准，不自动恢复或覆盖这些改动。封存包保留当时10页、248个OMML对象的可复现版本。历史计时采用主实验CSV口径：动态1.1445 ms、静态1.2868 ms，不能回退到0.919/0.998 ms。

本次目标是继续研究，并比较后续方案。请先用简短清单说明实际读了哪些材料，再评价交接包中的六个候选方向，补充你自己的判断，给出推荐顺序及理由。每个方向都要说明：具体问题、相对本项目和近邻文献的增量、候选创新、关键推导、最小实验、强基线与消融、所需资源、失败条件和可形成的成果。请优先细化最有希望的1～2条路线，给出2～4周可执行的启动计划。

已有工作是同一叶片内部柔性支路的实际传递转矩协调；不是三片叶片独立变桨。不要把“双驱改三驱”、已有ADRC/ESO/QP或只替换优化器当作独立创新。现有参数与随机范围主要是假设模型，未完成实物辨识或整机验证。已有N200及各N40已被反复观察，只能作为回归/开发资料；新方法须另设独立确认集。

保持冻结论文、代码和数据可追溯；后续实现放入新实验目录，以旧动态分配为主要增量基线。先完成方案与证据评估，再根据我选定的方向开展新算法实现。缺少的硬件条件、设计阈值或文献全文请明确列出，不编造。若当前环境无法访问这些本地路径，请说明实际可读范围。
'''


HANDOFF = r'''# 本次对话与项目交接

更新日期：2026-10-22，按用户所在时区Asia/Tokyo记载。本轮任务是准备新对话接续材料及后续研究候选方案，没有执行新算法实验、重新整定或更改论文正文。

## 1 当前该从哪里继续

项目根目录是`D:/Three motors journal`。当前任务已从期刊稿反复精修转向“在既有项目上继续研究、比较多个方案与创新点”。首先读本交接文件和方案文件，再按`项目读取清单.md`进入代码与证据。

论文主线是三台PMSM经三条柔性传动支路共同驱动同一片叶片。上层控制共同桨距运动，下层协调实际传给叶片的支路转矩。三电机数量本身、一般ADRC、一般ESO、一般QP和静态容量比例分配都不是可以单独主张的新贡献。

当前期刊目标已沿对话由《电气传动》《电工电能新技术》推进到《电工技术学报》模板；前两刊版本是历史分支，不默认继续同步修改三份文稿。没有在本轮取得实际投稿、录用或外部真实同行评审的证据。此前nature-reviewer输出属于模拟审查。

## 2 必须区分的两个文稿版本

|对象|路径或位置|状态|
|---|---|---|
|当前同名工作稿|`paper/template_format_20261013/电工技术学报模板版/终稿/三电机共驱叶片变桨协调控制仿真研究_电工技术学报_终稿_20261021.docx`|10月22日读取时已再次修改；结构与封存稿不同|
|已核验封存稿|同目录`终稿与可复现程序_20261021.zip`内的同名DOCX|10月21日曾按Word 2016导出检查，10页；可逐字节重建|
|本交接包的只读副本|`输入快照/当前工作稿_20261022.docx`与`输入快照/已核验封存稿_20261021.docx`|供新对话对照；不替换项目原件|

__VERSION_BLOCK__

当前工作稿有20个`Equation.DSMT4`对象、20个嵌入部件，OMML数量较封存稿减少20。该结构与20个显示公式转为MathType相符，但本轮未逐一解析新OLE内部内容，不能仅按对象数量判定公式完全正确。纯文本读取这些段落时往往只看到公式编号，不能误判公式已丢失。

按`w:t`纯文字序列对齐，本轮发现删除了13段图表注释，其中包含图1符号/外负载说明、表1参数折算说明、图3～6解释、样本统计口径及历史计时环境说明。六幅图的图片字节相同，图6的显示尺寸变小。具体差异见`核验/当前工作稿与封存稿差异.json`。这些是读取事实，不能据此擅自恢复作者改动；需要查证被删说明时可查封存稿和历史依据。

“248个OMML、图5/6均宽7.7 cm、10页已核验”描述的是封存稿。新对话编辑当前稿时应以当前的228个OMML和20个OLE等实际结构为基准，重新计算数量与哈希。

## 3 本次长期对话已经完成的工作

|阶段|已经完成的工作|接续时的含义|
|---|---|---|
|公式和术语|导出按1～20编号的MathType EPS；统一共驱系统、上层运动环、可用容量、总转矩给定、参考折减、同外环静态、反算抗饱和等词语|不得按早期旧术语反向替换；上下标和变量物理意义需要对照符号定义|
|图件|图1柔性结构、图2信息流及图3～6结果图逐轮修改；图5/6在封存稿中是双栏正文内的单栏图|图1/2有可编辑SVG和Python工程；没有把这些源文件伪称为原生Visio VSDX|
|格式|按三种中文期刊模板分别整理，最终TCES版本在“终稿”目录|少留大块空白，中文宋体、西文/数字Times New Roman；二级标题文字黑体不额外加粗|
|研究文字|恢复引言和连续学术叙述；保留一次文首英文摘要；删除重复文末英文摘要及正文作者核对标记|不能再自动恢复重复英文摘要或“待作者核对”占位|
|事实修订|传统基线结构、PI候选网格、零增益记忆状态、区间解释、重构误差边界、计时口径等按冻结证据修正|作者明确选择“冻结结构和参数优先”，不是照未经核对的改稿建议改数据|
|符号与计时|极对数改为实际下标形式n_p，共6处；图2补信号标注；补齐历史硬件及两进程记录|论文n_p与冻结代码plant.p对应，动量p及预测上标p含义仍不同|
|复现交付|封存文稿、图源、MathType、四组代码和配置、CSV、便携入口及核验结果|已验证入口可供回归；后续新方法应复制到新实验目录|

作者简介已确认：庄云龙，男，在读硕士研究生，研究方向为电机设计与控制，邮箱`xuan1098@126.com`。无需再次询问这些已给出的信息。

## 4 模型与信息接口

对象为14状态机电模型：每台电机的机械角、机械角速度、d/q轴电流共12个状态，加叶片桨距角β和角速度ν。柔性变形为δ_i=θ_i/N_i−β，实际支路转矩为τ_i=k_iδ_i+c_i(ω_i/N_i−ν)。叶片受三支路转矩之和、外负载和摩擦作用。需严格区分分配指令、已实现电磁驱动转矩、叶片侧实际传递转矩。

控制器以运动、电流测量、驱动器上报容量和固定名义参数为输入。参数随机真值、真实降额时刻、噪声真值及实际τ供对象积分/离线评价，不进入控制器。母线电压、温度、报告时间戳等后续新增测量若引入，必须让比较方法获得同等信息或单独做信息消融。

上层采用总角动量等效速度v及ESO/ADRC运动环，参考轨迹可按容量短缺折减。下层使用角动量差支路转矩重构、11状态名义柔性预测、30 ms终点前瞻和三变量严格凸QP。对象积分步长0.1 ms，上层/分配周期1 ms，确认轨迹6 s。原始参考与折减参考分别评价，不能只看折减后的容易目标。

现有预测器在控制器初始化时建立并缓存；不能把“首次缓存矩阵指数”写成后续新贡献。原QP已采用三变量27种活动面枚举，并带可行投影回退；也不能把普通活动集枚举再写成新算法。

`source/+coord/defaults.m`只是默认参数，并不等于最终冻结整定结果。复现须读取`frozen_selection.mat`或确认批次`jobs.mat`，优先使用便携包的`confirmation_jobs.mat`。

## 5 四组冻结实验及关键结果

|标签|原始目录（均在results下）|用途|
|---|---|---|
|N200|`s6_formal_20261008_153032_765`|四工况、200组、5方法、1000条确认轨迹|
|PI40 / Phase94|`s6_observer_pi_full_20261008_171009_307`|独立40组，同观测器直接转矩PI对照|
|PI_low_grid / Phase95|`s95_pi_lowerbound_full_20261008_174230_216`|另一个40组低增益及反算记忆对照|
|pureFF40 / Phase96|`s96_pure_feedforward_full_20261008_180609_532`|另一个40组真正无积分、无反算记忆纯前馈对照|

各实验独立，不合并N，不将不同40组的差值相加。已阅读过的旧确认集可做回归和诊断，不再作为新方法的盲确认集。

|冻结事实|数值/解释|
|---|---|
|主实验动态相对同外环静态的实际比例偏差RMS|1196.603→800.742 N·m，降低33.08%；平均配对差−395.861 N·m，95%区间[−425.496，−366.691] N·m|
|纯前馈独立40组|动态减纯前馈的平均差−356.750 N·m，区间[−422.606，−292.461] N·m|
|直接转矩PI独立40组|动态减PI平均差−602.847 N·m，区间[−685.457，−524.297] N·m|
|角度主匹配对比|区间跨零；动态相对静态56/200组角度RMSE较大；相对纯前馈11/40组较大；未作等效性检验|
|相对主从PI的完整架构|角度RMSE均值降低54.02%；比例偏差差−16.043 N·m，区间[−33.207，1.319] N·m跨零，87/200组动态较大|
|峰值转矩均值|动态58.093、静态57.205、主从49.927 kN·m；协调/跟踪改善不等于峰值或寿命同步改善|
|重构误差|控制时刻单支路重构RMS均值1851.877 N·m；Dρe及30 ms窗内传播尚未量化|
|电流与计时|动态/静态瞬时最大超限均约0.307 A；动态求解段轨迹P95最大1.1445 ms、静态1.2868 ms，均test_039|

原稿在若干早期版本使用0.919/0.998 ms，后因原始CSV核对纠正。作者已明确选择主实验CSV口径，不能回退旧数字。上述1.1445 ms还不含预测传播和目标函数组装，且超过1 ms周期，现有证据不支持完整控制任务硬实时性。

历史计时平台由作者确认：AMD Ryzen 7 8845H，8核16线程，16 GB内存，Windows 11，MATLAB R2021b。原批次实际为两个独立后台MATLAB进程，未单独预热；每轨迹采用完整求解调用序列取P95，再跨200条取最大。当前OS具体build不能回填为历史build。

冻结传统转矩均衡PI使用名义弹性/阻尼估计，比例/积分增益为0.15、0.6。直接转矩PI初始网格为{0.05,0.15,0.3,0.6}×{3,9,27}，低增益网格为{0,0.01,0.02,0.05}×{0,1,3}。零增益端点仍保留Kaw反算状态，与Phase96真正纯前馈不同。作者已要求保留这些冻结定义，早期改稿中给出的不同数字不再适用。

## 6 现有证据可以支持什么

可支持：在指定假设模型、信息接口、工况和样本内，组合动态分配机制相对明确的匹配分配基准，改善叶片侧实际转矩比例偏差。

尚待完成：预测偏差项、相对角速度项、初态重构、30 ms时域的逐项消融；差模误差分布与传播；参数实测辨识；峰值载荷约束；多维能力与报告时效；完整非线性/切换系统稳定证明；目标硬件完整任务时序；HIL或实物试验。没有公平的双驱/三驱结构数量比较，也没有节能、延寿、任意卡死容错或现场安全性证据。

对Dρ=I−ρ1ᵀ，仅在1ᵀρ=1时有Dρρ=0。它抵消的是沿ρ的误差分量；等容量时才与通常的等幅公共分量重合。ρ非等比例时，不应把任意三支路相同误差都说成自动抵消。Dρ通常是斜投影；不要直接套用正交投影性质。报告份额跳变时也要处理Dρ变化，而不是只看固定ρ代数。

## 7 现有复现入口与验证层级

从“终稿/复现程序”进入，先读`复现说明.md`。可用入口为`一键复现.ps1`、`verify_results.py`、`replay_frozen.m`、`recompute_statistics.m`。`code/`下是未改动的历史源码，部分旧入口带历史路径，不宜直接运行旧full/resume脚本写回原工程。

10月21日已完成：四组各138份代码共552份哈希一致；6条6 s冻结轨迹重放、42项数值核对通过；72项配对均值/区间重算通过；文稿和图1、图2可在独立复制目录重建并逐字节比对。完整1360条确认轨迹未在那次打包中重新全部执行。本轮只整理交接，并未重复这些实验。

10月22日现场可见主实验1000个`test_s*.mat`，四组原始目录和确认配置均存在；详见项目目录核验。根目录旧交接中“旧run缺失”“仅静态检查”的说法描述较早状态，不应机械套用到当前目录。但存在文件也不等于本轮逐条核验过所有MAT。

## 8 接续时要保留的决定与工作习惯

- 新工作复制到独立实验目录，保留冻结配置、种子、源码快照、哈希、原始轨迹、完整失败及日志。不要为得到正结果删样本或改阈值。
- 先完成同信息、同任务、等预算的实际对比，再讨论方法收益；避免只比较论文文字。
- 模型/软件/HIL/实物/整机证据分级说明；不能互相替代。
- 符号先建全局台账，一符号一物理意义；极对数n_p、角动量p、预测上标p、拉丁v和希腊ν分开。
- Word文字修改只动指定文本节点，保护OMML、OLE及关系部件。当前稿不能用旧段落编号直接定位，更不能使用paragraph.text覆盖含公式段。
- 保留作者当前文献标引格式；过去曾要求红色标引，但10月21日输入稿已是另一保存状态，接续时现场检查，不盲目恢复旧颜色。
- 只保留文首一套英文摘要；正文不放作者核对占位。图表和新文字需要渲染核验；优先解决大留白而非不断缩小字体。
- 旧“表7候选网格废案”曾被明确删除；目前表7是电流与计时统计，两者不是同一张表。

## 9 下一轮建议先做的事

先完成M0诊断：在独立目录读取已有轨迹，量化Dρe及30 ms预测误差，识别峰值/能力切换时段，核对控制接口。然后从六个候选方案中选1～2条主线，不同时开发所有机制。优先比较A“差模误差约束下的协调”和C“报告时效与可用能力包络”；B“峰值约束”适合作为机械输出目标明确的替代或增量；F适合作为各主线的验证支撑。

已有2026-10-10硕士规划记载目标为2027年8月完成主要研究与完整论文稿、2028年6月毕业，可作为当前计划约束继续使用，若用户后来调整则以新要求为准。导师选题、台架/HIL条件、驱动器接口、允许阈值和学校要求尚未在本轮重新确认。方案文件均为候选研究假设，不是已经取得的创新成果。
'''


PLANS = r'''# 后续研究方案与候选创新点

## Material Passport

- Origin Skill: academic-research-suite / experiment-agent
- Origin Mode: plan
- Origin Date: 2026-10-22
- Verification Status: UNVERIFIED（指以下新方法与新假设；历史结果另有冻结证据）
- Version Label: research_options_20261022_v1
- 本轮产出：项目续研候选方案、实验设计和文献边界；未实现新控制律、未运行新方法。

## 先选什么

建议先用2～4周完成M0，再在A与C之间确定主线。A直接回应重构误差与闭环协调机理，C直接承接降额和迟报问题。若导师更看重机械载荷指标，可选择A+B；若更看重电机设计与机电约束，可选择C+E。F作为实现与实验验证贯穿其中。D涉及接触与混合动力学，适合资源落实后扩展，不宜和其他五条同时展开。

|方案|拟研究问题|可形成的候选增量|适用条件|主要风险|
|---|---|---|---|---|
|A 差模误差与鲁棒协调|重构误差怎样进入实际比例偏差和预测窗？|面向时变份额的误差分解、传播界及约束收缩|可先在现有MATLAB平台推进|误差界过保守，或只能解释而不能改善|
|B 峰值与协调共同约束|RMS改善为何伴随峰值上升？|多时刻实际支路转矩约束和跟踪—协调—峰值折中|有合理载荷/扭转限值或明确假设|靠放慢桨距任务换取更小转矩|
|C 报告时效与能力包络|上报容量过时，怎样避免不可执行需求？|带报告年龄和变化界的可用能力集及请求治理|能记录报告时间戳；最好有电压信息|未知瞬降下不可能仅靠上层迟报信息保证安全|
|D 间隙与接触状态协调|换向、脱啮和重接触时如何抑制冲击？|接触模式感知的出力分配及恢复逻辑|有可信间隙模型、辨识或台架|混合模型失配，切换抖振和误判|
|E 机电热能力与能耗|温升和转速变化下怎样分担出力？|校准的多维能力/损耗包络与输出约束协同|适合电机设计方向，需标定资源|参数辨识量过多，能耗“改善”源于少做功|
|F 完整任务实时实现|如何让整个控制任务适配1 ms周期？|结构化小规模QP实现、可行回退和目标端时序证据|有DSP/MCU或HIL接口时价值最大|仅换编译器/求解器不足以构成方法创新|

表中的增量均需完整近邻核读后确定。已有同一叶片三执行器转矩同步研究，不能把三驱结构本身作为空白。[Gambier 2025](https://www.mdpi.com/2076-0825/14/6/264) 给出了同齿圈三执行器算例；已有动态特性和幅值/速率约束下的QP分配方法，通用“动态加权QP”也需要具体差异。[Jing与Ma 2025](https://doi.org/10.1108/AEAT-01-2024-0025) 的出版社摘要可直接支持这一边界。

## M0 共同起步包 先建立机制诊断

**目的。** 找出当前组合方案在哪些阶段有效、哪里失效，再决定新方法针对何种误差。M0是诊断和证据补齐，不预先算作独立高创新算法。

**最小工作。** 在新目录中读取正常、降额、冲击负载和迟报的代表轨迹，保留0.1 ms对象记录与1 ms控制记录的对齐。计算单支路误差e=τ̂−τ、Dρe、Dρτ、预测终点误差、窗口内峰值及能力切换附近的误差贡献。若历史MAT未保存所需内部量，先检查字段，再按冻结配置重放少量代表样本补日志；不要改旧文件，也不要将诊断轨迹写成新独立确认结果。

**消融矩阵。** 预测转矩偏差项、相对角速度项、初态重构方式、预测时域应分别开关。现有`use_prediction`同时作用于两个代价项，不能把这一开关的收益单独归为某一个子项。先做预先列明的少量消融，再决定是否需要交互设计；按相同信息、相同外环、同一原始参考评价。

**产出。** 误差分解图、工况事件表、各子项开关定义、失败案例、原始日志索引和符号台账。若差模误差并不主导失配，转向B/C，而不是继续假定A一定有收益。

## A 面向时变份额的差模误差传播与鲁棒协调

**研究问题。** 单支路重构RMS较大时，哪些误差分量会改变支路比例协调？份额变化后，已有代数抵消是否仍足以解释闭环？

**候选创新。** 把“单支路估计精度”改成“与分配任务相关的误差分量”来设计误差约束，并将这种分量在柔性预测窗内的传播纳入分配。创新应落在可证明条件、可计算的界以及同信息条件下的增量，而不是再添加一个通用观测器名称。

令Dρ=I−ρ1ᵀ，1ᵀρ=1时Dρρ=0。可分解e=ρ(1ᵀe)+Dρe。连续区间内r=Dρτ的导数含有Dρτ̇−ρ̇1ᵀτ；ρ有跳变时需用离散更新或跳变映射。Dρ通常不是正交投影；全容量为零时也不能直接套用归一化份额假设。

**实现路径。** 先离线标定/界定误差，再研究名义状态预测中误差集的传播和决策相关约束收缩。不能把一个与U无关的误差常数加入代价，就声称控制律变鲁棒。若误差只有统计描述，结论应保持概率或经验层级；确定性结论需要确定的扰动/模型界。

**对照。** 当前冻结动态方案；在新协议下等预算整定的名义动态方案；仅误差诊断、固定经验裕度、传播裕度、传播加治理。外环、信息通道和任务相同。不要用真实τ反馈到新控制器。

**指标与退出条件。** 主要看实际比例偏差RMS及事件窗口超限，同时约束原始参考RMSE、任务时间和总出力。若改善只出现在估计误差而未传到实际输出，或代价是不可接受的保守降速，应缩小为机理研究或更换主线。需证明的是给定假设下的误差/可行性结论，不承诺完整14状态切换系统全局稳定。

**对应代码。** `momentum_observer.m`、`predict_state.m`、`predictor.m`、`allocate_dynamic.m`、`metrics.m`。建议先在这些冻结副本外增加诊断模块，再修改算法。

## B 多时刻转矩约束下的峰值抑制与出力协调

**研究问题。** 当前只优化30 ms终点，能否在跟踪要求不变时，同时控制窗口内的峰值与协调偏差？当前动态峰值均值58.093 kN·m高于静态57.205 kN·m，是可直接针对的缺口。

**候选创新。** 基于实际传递转矩预测而非仅电磁转矩指令，在短窗多个时刻构造峰值约束，并给出峰值、协调与跟踪之间可解释的折中。新增成果应与当前终点预测方案同外环对照。

若τ(t_j)=a_j+B_jU，对各支路设置上下界可保持线性约束；加入已论证的预测误差裕度后再讨论鲁棒性。多个采样节点满足不代表整个区间都满足，需要加密检查、插值误差界或连续区间极值分析。若把弹性储能硬约束写成二次形式，问题可能变成QCQP/SOCP；不能继续称作完全相同的三变量QP。把储能放入二次目标可保留QP，但它不是硬峰值保证。

**最小实验。** 先在原负载阶跃、重载切换与容量骤变中比较终点代价、窗口代价、窗口约束三种版本，再在新独立样本中确认。报告峰值分布和最差轨迹，不只比较跨样本平均峰值。

**公平性。** 使用相同原始参考与允许跟踪带宽。跟踪非劣界和负载上限在确认前由应用或台架约束确定；缺少物理限值时先给Pareto曲线，明确阈值是假设，不能选择最有利的后验阈值。

**退出条件。** 若只有增加完成时间才降低转矩，或可行集经常为空，优先调整任务可达性与治理，而不是宣称全面性能改善。

## C 考虑报告年龄的可用能力包络与参考治理

**研究问题。** 迟报期间“上报能力可行”与“真实驱动可执行”分离，如何利用可用信息减少短缺和恢复冲击？

**候选创新。** 将报告时间戳、可校准的变化速率界、电压/转速约束以及观测误差共同形成方向相关的能力集，并据此设计总需求与份额更新；关键是明确何种信息条件能够提供何种约束保证。

示例起点：若能力下降速率有已知界d_i、报告误差界ε_i，则旧报告c_i(t_i)的保守下界可写为max(0,c_i(t_i)−d_i(t−t_i)−ε_i)。正负方向应分别处理，公式中的常数必须有来源。任意未知瞬降时，上层迟报信息本身无法保证瞬时不越流，需要本地保护和恢复逻辑。

**实验设计。** 2×2设计比较“新能力集有/无”和“新治理有/无”；均与当前名义动态分配匹配。另设报告延迟、丢包、缓降、突降与恢复。原协议的5～25 ms迟报是已观察开发范围，新确认集须独立生成；新范围依据通信接口或明确假设确定。

**评价基准。** 同时保留相对上报份额的历史指标及相对公共物理能力基准的离线指标。所有方法使用同一评判份额，不能各用各自估计ρ打分。报告总转矩短缺、原始参考误差、完成时间和电流越限峰值/持续/积分。

**退出条件。** 如果主要问题来自电压或模型失配而不是报告年龄，先转E/A；若能力下界长期为零，只能说明假设过宽，需要补测或限定工作区。

## D 齿隙和重接触条件下的模式感知协调

**研究问题。** 实际支路发生开隙、接触换向及重接触后，线性弹簧—阻尼预测如何失效，怎样抑制再次接触冲击？

**候选创新。** 在合法测量下判别/估计接触模式，将模式一致的实际传递转矩预测、负载重分配和无突变恢复结合起来。不能将“模型加一个死区”本身视为方法创新。

**建模要点。** 先定义正接触、开隙、负接触三种机械状态，明确开隙时哪些弹性和阻尼作用实际存在；校核能量耗散与符号。卡死与驱动失效是不同拓扑：机械锁死若没有离合/释放通道，其他电机不一定能实现顺桨，不能只设电流上限为零就声称卡死容错。

**最小实验。** 先做可重复的小幅换向和负载换向，比较线性模型、只加非线性对象、模式感知控制及模式误判情况。评价接触峰值、恢复时间、转矩协调、极限环和驱动电流。初期不同时加入抱闸、卡死、磨损、气弹等所有机制。

**资源与退出条件。** 最好有间隙测量或可辨识台架；仅假设死区时明确模型范围。若传感信息不足以可靠辨别模式，转为保守控制/模式区间，而不是用仿真真实模式反馈。

## E 机电热约束下的可达转矩与能耗分配

**研究问题。** 当前容量由电流限值换算，如何在电压受限、转速和温升变化时得到更可信的可达出力，并避免某支路长期过热？

**候选创新。** 校准电磁损耗与热动态，形成带持续时间的方向相关可用容量，再与柔性输出协调和跟踪约束联合设计。若只按效率图分配电磁转矩，已有直接近邻。[Chen等2024](https://www.mdpi.com/2227-9717/12/6/1072) 已研究自更新损耗估计与多电机节能分配，不能把一般节能控制分配当作新空白。

**实施顺序。** 先闭合电参数单位、转矩常数与机械参数来源；再标定损耗/温升。可从单个集总热状态开始，温度符号另立台账，避免与预测时域混用。准稳态电压电流包络只适用于其假设，不能自动覆盖弱磁和快速暂态；先完成一个受限工作区，再扩展。

**对照与指标。** 相同桨距任务、任务时间、负载功和初始热状态下，比较电能、损耗、最大温度、支路转矩偏差与峰值。没有热模型校准或温度测量，不能声称真实温升受控；温度下降也不等于已经证明寿命提升。

**与师兄工作的关系。** 原电机电磁设计/有限元成果应注明来源。只有独立完成了新设计、辨识或优化并有原始记录，才能作为本人新增设计贡献。该路线适合电机设计方向，但资源需求高于A/B/C。

## F 具有可行回退的结构化QP实现与目标硬件验证

**研究问题。** 桌面求解段P95已超过1 ms，如何在目标硬件上为采样、观测、预测、分配和I/O安排完整预算？

**候选创新。** 围绕本问题的三变量等式约束结构，研究二维约化、活动面筛选/预计算、数值条件和截止期内的可行回退，并验证算法近似对闭环约束与协调性能的影响。原代码已经缓存预测器且枚举27活动面，不能将这些既有实现重新称为新贡献。

**最小实验。** 先采集同一批实际QP实例，在MATLAB原实现、编译后的同算法和结构化新实现间比较解误差、KKT/约束残差、最差耗时和失败。OSQP可作为公开工程对照，其官方文档已有固定维度C代码生成能力；简单替换求解器不足以支撑独立创新。[OSQP代码生成](https://osqp.org/docs/codegen/index.html)

然后在目标端计量T采集+T变换+T观测+T预测+TQP+TI/O及调度抖动。P95、观测到的最大值和严格WCET分别报告；不能用桌面平均/P95或一次HIL成功代替硬实时证明。是否预热、并发、编译优化、缓存、计时边界和异常回退须写清楚。

**资源与退出条件。** 有实际目标端时优先推进。只有PC时先形成结构化求解与数值稳定性研究，保留硬件验证为待做；若性能变化完全来自编译而没有方法或系统证据增量，可作为论文实现章节，不硬凑新方法论文。

## 两种推荐组合与一条资源较重的组合

|组合|建议题目方向|研究链条|适用情况|
|---|---|---|---|
|A+C+F|考虑观测误差与能力报告时效的多电机共驱变桨协调控制|差模诊断→误差/能力集→需求治理→目标实现|沿既有项目继续，方法逻辑最连贯|
|A+B+F|面向实际支路转矩与峰值约束的共驱变桨预测协调控制|误差界→多时刻转矩约束→跟踪/协调折中→验证|希望紧扣机械出力与原论文峰值问题|
|C+E+F|机电热能力约束下的多电机共驱变桨出力分配|参数/损耗标定→可用能力→分配与治理→HIL/台架|导师偏电机设计且有标定和实验资源|

建议暂不把D叠加到上述全部机制；可先作为限定压力模型。公平双驱/三驱比较可作为辅助工作，但必须预先固定总额定容量、单驱额定、总质量/成本等比较口径，不能混用不同口径后概括“三驱天然更好”。现有求解器固定3变量，n=2试验须相应扩展求解器和模型，不能仅把某支路电流设零视为等价双驱结构。

## 新实验的共同规则

1. 主要增量比较是“新方法−现有名义动态分配”；同时保留原冻结版本和按新协议等预算整定的名义版本，避免以旧参数故意削弱对照。
2. 先确认控制器能获得哪些信号，再冻结接口。真参数、真实τ、真实故障时刻、真实接触模式仅用于对象与离线评价。
3. 训练、开发、验证、最终确认分离；旧N200/N40已经被观察，不能作为新方法独立确认。先用少量试点估计方差和最小有意义效果，再确定确认样本量，不预先保证N=200一定“显著”。
4. 配对同参考、同参数、同噪声、同负载与报告过程。份额指标改善还须检查是否靠减速、总出力下降或任务未完成获得。
5. 预先声明主要指标、跟踪非劣界、物理限值、主要比较和多重比较策略；保留全部失败分母、数值异常、越限及不利样本。
6. 实现位于新的`experiments/`子目录；输出、源码快照与哈希位于新的`results/`子目录。不要直接覆盖现有冻结目录或正式稿。

## 推荐的前四周启动安排

|周|工作|可交付与决策|
|---|---|---|
|第1周|读取冻结配置和代表轨迹；建立符号/信息台账；核对当前稿与封存稿；整理近邻差异|版本与来源清单；M0指标定义；一页A/C或A/B对比|
|第2周|在独立目录做差模和窗口预测诊断；明确各消融开关；核实驱动接口和可用硬件|诊断图、事件窗口与失败样本；决定主线是否仍成立|
|第3周|只实现一个最小新机制，例如报告年龄收缩或固定可解释误差裕度；构造同信息基线|代码、确定性机制例、数值检查；解释控制律到底改了什么|
|第4周|小规模独立试点与Pareto分析；记录计算开销；决定继续、缩小或转向|冻结下一阶段协议草案，或明确停止理由；不将试点当最终确认|

新方法尚未实现，因此本计划没有伪造的可执行新算法命令。已有冻结回归入口见交接文件。下一对话根据选中的主线生成明确入口、运行预算、日志字段和验收阈值。
'''


LITERATURE = r'''# 文献初筛与候选创新边界

检索日期：2026-10-22。这里是围绕候选方向的定向初筛，不是穷尽性综述或“首次”认证。只将出版社、作者机构/论文原文和官方软件文档作为本轮依据；未取得全文的条目不作全文缺失断言。

|来源|本轮可核对层级|已覆盖的内容|对本项目的限制或启发|
|---|---|---|---|
|[Gambier 2025, Synchronised Control of Multiple Actuators of Wind Turbines](https://www.mdpi.com/2076-0825/14/6/264)，DOI 10.3390/act14060264|出版社搜索返回含第4.3节文本，机构元数据复核；直接再次打开遇429，未绕过限制|同一齿圈三执行器转矩同步，PI同步器算例|不能声称首次同叶片三驱；可比较柔性支路、时变能力份额及受约束实际出力机制。其同齿圈算例刚性联接不等于全文所有模型无柔性|
|[Jeong等2025, Operational Pitch Actuation Dynamics for Offshore Wind Turbines Ranging from 5 to 50 MW](https://onlinelibrary.wiley.com/doi/full/10.1002/we.2975)|出版社全文方法与摘要可读|结合变桨执行动力学和叶片气弹载荷估计需求，使用OpenFAST|实际转矩需求和机型缩放已有研究；公开参考机型载荷也不等于本项目电机/传动实物辨识|
|[Jing与Ma 2025, Constrained dynamic control allocation based on frequency characteristics of actuators for attitude control systems with parametric uncertainties](https://doi.org/10.1108/AEAT-01-2024-0025)|出版社摘要；全文受访问限制|动态权重QP、执行器频率特性、位置/变化率约束及鲁棒控制|一般“动态分配+约束+不确定性”不能直接作为新颖性；后续需要核读其控制律与本问题的差异|
|[Jung与Kim 2023, A Passive Decomposition Based Robust Synchronous Motion Control of Multi-Motors and Experimental Verification](https://pmc.ncbi.nlm.nih.gov/articles/PMC10490728/)|原论文公开归档与出版社版本信息|多电机无源分解与同步控制|不能声称首次把整体运动和内部相对运动分开；A应针对时变容量份额和实际传递转矩误差|
|[Chen等2024, An Online Energy-Saving Control Allocation Strategy Based on Self-Updating Loss Estimation for Multi-Motor Drive Systems](https://www.mdpi.com/2227-9717/12/6/1072)|出版社摘要及方法概述|自更新损耗估计、多电机节能分配及HIL验证|E需要明确柔性实际出力、热持续能力或校准机制的增量，不能重复一般损耗分配|
|[OSQP代码生成官方文档](https://osqp.org/docs/codegen/index.html)|当前官方接口说明|固定维度参数化QP的嵌入式C代码生成、向量/矩阵更新模式|F不能只把既有库用于本模型就概括为算法创新；应比较本问题结构、数值残差与完整任务时间|
|[OpenFAST ServoDyn官方文档](https://openfast.readthedocs.io/en/main/source/user/servodyn/input.html)|当前官方输入接口说明|用户定义、Simulink/LabVIEW、Bladed式DLL等变桨控制接口|后续可研究气弹—执行机构接口；接口存在并不说明已经包含本项目三电机内部传动模型|

以上对“已有内容”的摘述刻意限定在可读来源范围。六个方案中的具体推导、组合方式和预期收益属于本轮候选思路，不是这些文献已经证明的结论。

后续查新建议按“对象—协调变量—信息—约束—理论—验证层级”六列建差异表。至少补查：传递转矩观测与差模误差；时变份额/报告时延控制分配；多驱齿隙接触协调；热/持续时间可用容量；小规模QP与硬实时可行回退。先核读最接近的5～10篇全文，再决定题名和可主张的创新边界。检索未命中不等于不存在。
'''


def reading_list():
    paths=[
        ('当前版本差异','docs/研究接续_20261022/核验/当前工作稿与封存稿差异.json','先分清工作稿与封存稿'),
        ('旧硕士规划','docs/masters_plan_20261010/研究延续与硕士论文方案_20261010.md','沿用已记录的研究目标；旧来源状态需结合本轮核验'),
        ('师兄原研究边界','docs/masters_plan_20261010/phase2_sources/thesis_comparison_evidence.md','已有三机扩展与ADRC，不当作新空白'),
        ('对象方程','source/+pitch/plant_rhs.m','14状态方程与实际输出τ'),
        ('控制器接口','source/+pitch/controller_step.m','合法信息、ESO、预测缓存和分配调用'),
        ('离散仿真','source/+pitch/simulate.m','采样/积分顺序与记录字段'),
        ('参考与场景','source/+pitch/reference.m','原始参考定义'),
        ('场景/容量','source/+pitch/scenario_at.m','对象真实容量和上报过程'),
        ('本地电流环','source/+pitch/current_controller.m','本地真实限幅与指令执行'),
        ('动量重构','source/+coord/momentum_observer.m','重构信号和状态'),
        ('预测器','source/+coord/predictor.m','11状态及30 ms传播'),
        ('初态重构','source/+coord/predict_state.m','估计力矩如何进入初始柔性状态'),
        ('可行集','source/+coord/feasible_set.m','幅值/斜率交集、放宽及总和裁剪'),
        ('动态分配','source/+coord/allocate_dynamic.m','目标、时间统计边界、回退'),
        ('QP求解','source/+coord/solve_box_qp.m','现有27活动面枚举'),
        ('PI对照','source/+coord/allocate_observer_pi.m','积分、Kaw和零增益记忆'),
        ('纯前馈','source/+coord/allocate_capacity_feedforward.m','与记忆版本区分'),
        ('指标','source/+coord/metrics.m','状态时刻和控制时刻的统计口径'),
        ('旧采样协议','source/+study/sample.m','假设摄动和四工况，只作历史开发/回归'),
        ('旧整定','source/+study/candidate.m','默认值与冻结选择不能混淆'),
        ('配对统计','source/+study/statistics.m','原N200配对与bootstrap'),
    ]
    records=[]
    lines=['# 项目读取清单','',
           '先读交接和候选方案，再读取下表。研究方法以冻结配置、原始CSV及对应源码为证据；不要扫描整个paper依赖目录后把渲染库误当控制程序。','',
           '|顺序/用途|项目相对路径|读取重点|','|---|---|---|']
    for label,rel,purpose in paths:
        p=ROOT/rel;assert p.is_file(),str(p)
        records.append({'role':label,'path':str(p),'bytes':p.stat().st_size,'sha256':sha(p)})
        lines.append(f'|{label}|`{rel}`|{purpose}|')
    lines += ['', '## 冻结副本与可运行入口','',
              '“终稿/复现程序/MATLAB/N200/code/source/”等四组目录保存各自冻结源码。根source便于查函数；开展方法比较时核对该文件是否与目标批次冻结版本一致。',
              '确认配置为各组`confirmation_jobs.mat`；同时保存`frozen_selection.mat`、`sample_manifest.csv`、`paired_metrics.csv`和`paired_comparisons.csv`。默认参数不能替代最终选择。',
              '可运行入口：`终稿/复现程序/replay_frozen.m`、`recompute_statistics.m`、`verify_results.py`；先读同目录`复现说明.md`。本轮交接没有执行这些入口。','',
              '## 辅助材料','',
              '- `本次对话可见文本摘录.md`：检索关键作者决定，不必整份一次性塞入上下文。',
              '- `项目文件元数据索引.csv`：按相对路径查文件；仅元数据，不代表全部内容已审核。',
              '- `项目结构与实验目录核验.json`：实验CSV行数、配对案例数量、MAT文件存在性与批次路径。',
              '- `输入快照/`：本轮捕获的现稿与封存稿，方便做版本比较。',
              '- `核验/20261021封存交付核验.json`：仅对应当日封存文稿的通过记录。',
              '- 根目录旧`README/HANDOFF/NEXT_CHAT_CONTEXT/IMPLEMENTATION_STATUS`保留了历史说明；顶部新入口优先，旧段落中的来源缺失、稿件页数和状态不可无条件沿用。','']
    write('项目读取清单.md','\n'.join(lines));json_write('关键文件索引与哈希.json',records)


def update_pointers():
    backup=OUT/'旧入口备份';backup.mkdir(exist_ok=True)
    banner='''> 2026-10-22研究接续入口已更新：先读 [新对话开始这里](新对话开始这里.md) 及 [本次对话与项目交接](docs/研究接续_20261022/本次对话与项目交接.md)。现任务为后续方案比较与研究规划。当前工作稿已含228个OMML与20个MathType OLE，并与10月21日封存稿存在注释、图6尺寸差异；不要以旧数量覆盖现稿。四组2026-10-08原实验目录及配置当前可读，旧“源run缺失”描述仅是历史状态。正文/数据本轮未修改，新研究候选未实现。\n\n'''
    updated=[]
    for name in ('NEXT_CHAT_CONTEXT.md','HANDOFF.md','IMPLEMENTATION_STATUS.md'):
        p=ROOT/name;old=p.read_bytes();target=backup/name
        if not target.exists():target.write_bytes(old)
        if not old.decode('utf-8-sig').startswith('> 2026-10-22研究接续入口已更新：'):
            p.write_text(banner+old.decode('utf-8-sig'),encoding='utf-8')
        updated.append(name)
    entry='''# 新对话开始这里

更新时间：2026-10-22。当前目标是承接三电机共驱变桨项目，比较后续研究方案与候选创新点。

1. 先读 [本次对话与项目交接](docs/研究接续_20261022/本次对话与项目交接.md)。
2. 再读 [六个后续研究方案](docs/研究接续_20261022/后续研究方案与候选创新点.md)。
3. 按 [项目读取清单](docs/研究接续_20261022/项目读取清单.md) 进入论文、冻结配置、关键代码和CSV。
4. 需要追溯作者原话时，检索 [对话可见文本摘录](docs/研究接续_20261022/本次对话可见文本摘录.md)。
5. 新对话可直接粘贴 [启动提示词](docs/研究接续_20261022/新对话启动提示词.txt)。

当前同名工作稿与10月21日ZIP内的已核验稿不同。当前稿为228个OMML加20个MathType OLE，删去13段图表注释，并缩小图6。两个版本均已在交接包中单独留存和记录哈希，任何新编辑先核对现场版本。

后续建议先做差模误差/预测窗诊断，再在A+C或A+B路线中选主线；F作为实时实现验证支撑。所有新方案均为待验证假设。旧论文和实验数据保持冻结，后续实现放入新实验目录。
'''
    (ROOT/'新对话开始这里.md').write_text(entry,encoding='utf-8')
    return updated


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    versions=snapshot_versions();conversation=export_conversation();files=inventory()
    block=(f"当前工作稿SHA-256：`{versions['current_sha256']}`。\n\n"
           f"封存稿SHA-256：`{versions['archived_sha256']}`；封存ZIP SHA-256：`{versions['archive_package_sha256']}`。\n\n"
           f"本轮读取结构：当前{versions['current_structure']['paragraphs']}段、{versions['current_structure']['OMML']}个OMML、{versions['current_structure']['OLE']}个OLE；"
           f"封存稿{versions['archived_structure']['paragraphs']}段、{versions['archived_structure']['OMML']}个OMML、{versions['archived_structure']['OLE']}个OLE；两稿均7表、6图、4节。")
    write('本次对话与项目交接.md',HANDOFF.replace('__VERSION_BLOCK__',block))
    write('后续研究方案与候选创新点.md',PLANS)
    write('文献初筛与创新边界.md',LITERATURE)
    write('新对话启动提示词.txt',START_PROMPT)
    reading_list();updated=update_pointers()
    script_target=OUT/'整理脚本/prepare_research_handoff_20261022.py'
    script_target.parent.mkdir(exist_ok=True)
    if Path(__file__).resolve()!=script_target.resolve():shutil.copy2(Path(__file__),script_target)
    assert sha(FINAL/PAPER_NAME)==versions['current_sha256']
    assert sha(PACKAGE)==versions['archive_package_sha256']
    # Verify main documented targets and prevent empty handoff artifacts.
    required=['本次对话与项目交接.md','后续研究方案与候选创新点.md','项目读取清单.md','新对话启动提示词.txt',
              '本次对话可见文本摘录.md','文献初筛与创新边界.md']
    assert all((OUT/name).stat().st_size>500 for name in required)
    report={'status':'PASS','date':DATE,'source_documents_unchanged':True,'source_archive_unchanged':True,
            'new_algorithms_run':0,'MATLAB_runs_this_task':0,'candidate_plans':6,
            'visible_conversation':conversation,'project_inventory_files':files['files'],
            'root_pointer_files_updated':updated,'pointer_backups':'旧入口备份',
            'working_doc_OLE_checked_internally':False,'working_doc_pagination_reverified':False}
    json_write('核验/交接包核验.json',report)
    selected=[p for p in OUT.rglob('*') if p.is_file() and p.suffix!='.zip' and p.name!='交接文件校验清单.json']
    manifest=[{'path':str(p.relative_to(OUT)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':sha(p)} for p in sorted(selected)]
    json_write('交接文件校验清单.json',manifest)
    archive=OUT/'新对话交接与研究方案_20261022.zip'
    with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for p in sorted([p for p in OUT.rglob('*') if p.is_file() and p.suffix!='.zip']):
            z.write(p,str(Path('研究接续_20261022')/p.relative_to(OUT)))
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for item in manifest:
            assert hashlib.sha256(z.read('研究接续_20261022/'+item['path'])).hexdigest()==item['sha256']
    print(json.dumps({'status':'PASS','out':str(OUT),'archive':str(archive),'zip_bytes':archive.stat().st_size,
                      'conversation_records':conversation['records'],'roles':conversation['roles'],
                      'inventory_files':files['files'],'current_SHA':versions['current_sha256'],'archive_SHA':sha(archive)},ensure_ascii=False,indent=2))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
