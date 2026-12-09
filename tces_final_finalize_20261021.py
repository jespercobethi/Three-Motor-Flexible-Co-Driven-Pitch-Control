"""Write reproduction instructions, verify frozen inputs and package final files."""
from __future__ import annotations
import argparse
import csv
import hashlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

BASE=Path('D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版')
ROOT=BASE/'终稿'
PROG=ROOT/'复现程序'
QA=ROOT/'核验记录'
NAME='三电机共驱叶片变桨协调控制仿真研究_电工技术学报_终稿_20261021.docx'
FIG1='图1_三电机共驱变桨柔性传动结构'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def prepare():
    versions={name:importlib.metadata.version(name) for name in ['python-docx','lxml','reportlab','Pillow','pypdf','pdfplumber']}
    (PROG/'requirements.txt').write_text(''.join(f'{name}=={version}\n' for name,version in versions.items()),encoding='utf-8')
    (PROG/'已验证环境.json').write_text(json.dumps(versions,ensure_ascii=False,indent=2),encoding='utf-8')
    helper=ROOT/'图件原工程/图2/tools/native_schematic.py'
    data=helper.read_text(encoding='utf-8')
    data=data.split('\ndef fig1():')[0]+'\n'
    old="POPPLER=Path('C:/Users/xuan1/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')"
    if old in data:
        data=data.replace(old,"import os, shutil\nPOPPLER=Path(os.environ.get('PDFTOPPM') or shutil.which('pdftoppm') or str(Path.home()/'.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe'))")
    data=data.replace("FONTDIR=Path('C:/Windows/Fonts')","FONTDIR=Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'")
    helper.write_text(data,encoding='utf-8')
    # Include the current editable Figure 1 script beside its source artwork.
    shutil.copy2(PROG/'文稿与图件/draw_fig1.py',ROOT/'图件原工程/图1/重绘图1.py')
    # Portable SVG audit, with the user-specified print-size thresholds.
    audit_path=Path('C:/Users/xuan1/.codex/skills/nature-figure/scripts/audit_svg_schematic.py')
    spec=importlib.util.spec_from_file_location('figure_svg_audit',audit_path)
    mod=importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
    result=mod.audit_svg((ROOT/'图件原工程/图1'/(FIG1+'.svg')).read_bytes(),6,8,80)
    assert mod.verdict(result) in ('PASS','PASS WITH WARNINGS')
    result['verdict']=mod.verdict(result)
    result['accepted_warning']='77 mm is the author-requested TCES single-column width; generic Nature widths do not apply.'
    (QA/'图1_SVG审查.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    manifest=[]
    for label in ('N200','PI40','PI_low_grid','pureFF40'):
        folder=PROG/'MATLAB'/label
        with (folder/'code_manifest.csv').open(encoding='utf-8-sig',newline='') as f:
            original=list(csv.DictReader(f))
        records=[]
        for r in original:
            rel=Path(r['path']).relative_to(Path('D:/Three motors journal'))
            path=folder/'code'/rel
            records.append({'file':str(rel),'sha256':sha(path),'matches_frozen_manifest':sha(path)==r['sha256']})
        assert len(records)==138 and all(r['matches_frozen_manifest'] for r in records)
        manifest.append({'experiment':label,'files':len(records),'all_frozen_hashes_match':True,'records':records})
    (QA/'四组冻结代码完整性核验.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (ROOT/'终稿使用说明.md').write_text('''# 终稿使用说明

本目录已按图1修改说明完成图件与关联文字修订。正式论文为本目录唯一一份顶层DOCX，Microsoft Word 2016实际导出为10页。历史修订稿保留在原目录。

## 文件位置

- 顶层DOCX：本次终稿。
- `复现程序/`：便携Python文稿重建、图1矢量重绘、冻结统计复核及MATLAB轨迹重放入口。
- `图件原工程/`：图1、图2的SVG、PDF、600 dpi PNG和可编辑源程序。
- `MathType公式/`：按论文编号命名的1～20号可编辑EPS，以及单独存放的未编号连续重构器公式。
- `历史计时依据/`：原批次日志、两后台进程证据、作者确认的硬件信息及对应代码。
- `核验记录/`：公式与版式保护、冻结代码哈希、重放数值、配对区间重算及分页检查结果。

## 快速运行

打开`复现程序/复现说明.md`，按“文稿与图件”和“MATLAB数值复现”两条入口运行。程序均写入新输出目录，不覆盖冻结文件。
''',encoding='utf-8')
    (PROG/'复现说明.md').write_text('''# 可复现程序运行说明

## 一 文稿与图件

已在Windows 11、Python 3.12、本机宋体与Times New Roman字体、Microsoft Word 2016下验证。Python依赖版本见`requirements.txt`与`已验证环境.json`。未使用SciPy或商业绘图库。

当前电脑可在此目录的PowerShell中运行：

```powershell
.\\一键复现.ps1
```

脚本会重新绘制图1，按冻结输入稿精准重建终稿，并复核四组CSV的配对均值和主要指标。输出写入`output/rebuild_时间戳/`。原有公式、表格、分栏、图2～图6和文献标引格式保存在输入DOCX内。

在其他电脑先安装Python依赖，并将Poppler的`pdftoppm`加入PATH；也可设置环境变量`PDFTOPPM`为其完整路径。本机Codex运行时会自动识别。可显式指定Python：

```powershell
.\\一键复现.ps1 -PythonPath 'C:\\Python312\\python.exe'
```

图1输出含SVG、PDF、600 dpi PNG及几何核验JSON；主文字8 pt、脚标6 pt，宽7.7 cm、高约5.19 cm。源图保持可编辑文本。正文括注按原意压缩为“拉丁字母，区别于ν”，以避免多出正文行和附加空白页；ν的叶片角速度含义已在首次定义处给出。

Word排版预览是可选步骤，使用`文稿与图件/export_word_pdf.ps1`，例如：

```powershell
.\\文稿与图件\\export_word_pdf.ps1 -DocumentPath '完整路径\\论文重建.docx' -OutputDirectory '新的预览目录'
```

Word只读打开并导出PDF，不保存输入文件。当前交付预览为10页。

图2原工程位于上一级`图件原工程/图2/`。需要重新输出时先复制该目录，再用Python运行其`重绘图2.py`；不要覆盖用于对照的源文件。图3～图6在此次文稿复现中按原嵌入图保留，其数值轨迹可用下述冻结配置重新生成。

## 二 MATLAB数值复现

已验证MATLAB R2021b。`MATLAB/`内四个子目录各自保存对应批次的138份原代码、冻结控制器选择、样本清单、原始逐轨迹CSV、统计CSV和完整确认批次配置`confirmation_jobs.mat`。原代码不修改，其SHA-256均与各自冻结清单一致。

在MATLAB中切换到本说明所在目录，运行：

```matlab
addpath(pwd)
replay_frozen('N200','smoke')
replay_frozen('PI40','smoke')
replay_frozen('PI_low_grid','smoke')
replay_frozen('pureFF40','smoke')
```

`smoke`实际运行首个动态样本及存在的同样本静态配对，共6条6 s轨迹。逐项比较角度RMSE、实际力矩份额偏差RMS、峰值力矩、转速、电流超限、超限积分及观测误差，输出原始MAT、数值核对CSV与JSON。此次42项核对全部通过。

完整确认集重放使用：

```matlab
replay_frozen('N200','full')       % 200组、5方法，共1000条轨迹
replay_frozen('PI40','full')       % 独立40组、3方法，共120条
replay_frozen('PI_low_grid','full')
replay_frozen('pureFF40','full')
```

完整重放按冻结配置串行运行，可能耗时数小时。各组结果分别保留，不合并实验样本，也不重新选择增益。原代码中的极对数属性名仍为`plant.p`，与论文符号`n_p`一一对应。

只复现统计量与95%配对区间、无需重跑仿真时，运行：

```matlab
recompute_statistics
```

该程序使用原样本顺序、各批次原twister种子、2000次公共配对抽样和原type-7分位数定义，核对72个均值与区间端点。本次全部通过。Python入口`verify_results.py`仅重算描述统计、回读保存的区间，不混同两种核验。

## 三 计时与验证记录

历史主实验计时仍以冻结CSV为准：动态1.1445 ms、静态1.2868 ms，均为test_039的轨迹P95。保存的计时口径、MATLAB版本、两后台进程和作者确认硬件信息见上一级历史依据目录。当前重放不将操作系统调度相关耗时强行比对为固定数值。

本次已完成文稿便携重建、四组冻结代码552份哈希核验、6条轨迹重放及72项配对统计量重算。正式全量仿真、整定和原实验数据未被覆盖。
''',encoding='utf-8')
    (ROOT/'修改与复现验证说明.md').write_text('''# 图1修订与终稿验证

## 图与正文

三条柔性支路各自连接叶片左侧三个不同接入点，传递转矩标注均在连线上方。减速器仍位于并联弹簧与阻尼之前。叶片框保留β、希腊ν，并新增Jβ、bβ；外负载采用下方向上进入叶片的独立箭头，负载下标load正体、时间t斜体，图注明确其阻碍正向变桨的定义。

英文图题、引言相关用语和英文摘要已同步更新。新增图注使用斜体变量及实际Word下标格式。式(4)前区分拉丁v与希腊ν；为维持紧凑分页，括注等义简写为“拉丁字母，区别于ν”。图1最终宽7.7 cm、高约5.19 cm，字形未缩小。

## 保护结果

与本次输入稿逐项比较，248个OMML公式对象XML、7个表格完整XML、全部分节与页面几何、段落属性以及原文献标引XML均保持一致。图2～图6的图片内容与显示尺寸保持不变。DOCX包中仅document.xml及图1图片部件更新。

仅修改第10、13、25、26、48段的文字及图1绘图段。论文统计数值、编号、控制参数、MathType方程内容均未改动。输入稿是作者当前保存的实际文件，独立保存在复现程序内，以SHA-256锁定。

## 运行验证

四组冻结代码各138份、共552份文件哈希全部一致。MATLAB R2021b实际重放6条冻结轨迹，42项数值核验通过；独立复算四组配对均值及95%区间，72项核验通过。文稿重建程序另在复制后的独立目录执行，产物与交付DOCX逐字节比对。

Word 2016只读导出的最终预览为10页，已逐页检查，图5和图6仍位于双栏正文内，各宽7.7 cm。未新增正文大面积留白。
''',encoding='utf-8')
    (ROOT/'artifact.md').write_text('Final TCES manuscript. Preserve source paragraph styles, all four sections and column geometry. Figure1 is 77 mm wide, 147 pt high, with 8/6 pt live text. Five text paragraphs and Figure1 drawing only; all 248 OMML objects, seven tables and citation XML remain identical. Native Word final preview has 10 pages, all visually inspected.\n',encoding='utf-8')
    print(json.dumps({'prepared':True,'code_files_verified':552,'folder':str(ROOT)},ensure_ascii=False))


def package():
    edit=read_json(ROOT/'正文与公式保护核验.json')
    render=read_json(QA/'最终预览/render_report.json')
    word=read_json(QA/'最终预览/word_export.json')
    assert edit['status']=='PASS' and all(edit['checks'].values())
    assert sha(ROOT/NAME)==edit['output_sha256']==word['document_sha256']
    assert render['pdf_pages']==render['page_pngs']==10
    assert word['math_objects']==248 and word['table_count']==7 and word['figures']==6
    geom=read_json(ROOT/'图件原工程/图1/图1几何与字体核验.json');assert geom['status']=='PASS'
    smoke=[]
    for label in ('N200','PI40','PI_low_grid','pureFF40'):
        result=read_json(QA/f'MATLAB_{label}_smoke/replay_report.json')
        assert result['all_passed'];smoke.append(result)
    ci=read_json(QA/'MATLAB_配对区间重算/bootstrap_reproduction_report.json')
    assert ci['all_passed'] and ci['checks']==72
    equation_source=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/MathType公式_20261014')
    for number in range(1,21):
        eps=ROOT/'MathType公式'/f'{number}.eps'
        assert sha(eps)==sha(equation_source/f'{number}.eps')
        assert b'MathType!MTEF' in eps.read_bytes()
    portable=read_json(QA/'便携复现核验.json');assert portable['document_byte_identical'] and portable['figure_png_byte_identical']
    record={'status':'PASS','manuscript':NAME,'manuscript_sha256':sha(ROOT/NAME),
            'actual_Word_PDF_pages':10,'visual_QA_pages':list(range(1,11)),
            'OMML_objects_XML_identical':248,'table_XML_identical':7,'original_sections_preserved':4,
            'figure1_mm':geom['size_mm'],'figure1_main_pt':8,'figure1_scripts_pt':6,
            'frozen_code_hash_matches':552,'smoke_trajectories':sum(s['trajectory_count'] for s in smoke),
            'smoke_numeric_checks':sum(s['numeric_checks'] for s in smoke),'paired_statistic_checks':72,
            'numbered_MathType_files':20,'unnumbered_MathType_files':1,
            'portable_rebuild':portable,'full_formal_simulation_rerun':False}
    (QA/'最终交付核验.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    selected=[]
    roots=[ROOT/'复现程序',ROOT/'图件原工程',ROOT/'MathType公式',ROOT/'历史计时依据']
    for folder in roots:
        selected += [p for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts and 'output' not in p.relative_to(folder).parts]
    selected += [ROOT/NAME,ROOT/'终稿使用说明.md',ROOT/'修改与复现验证说明.md',ROOT/'正文与公式保护核验.json']
    selected += [p for p in QA.rglob('*') if p.is_file() and p.suffix in ('.json','.csv','.log')
                 and '最终预览' not in p.parts]
    selected += [QA/'最终预览/render_report.json',QA/'最终预览/word_export.json']
    selected=sorted(set(selected))
    files=[{'path':str(p.relative_to(ROOT)).replace('\\','/'),'bytes':p.stat().st_size,'sha256':sha(p)} for p in selected]
    (ROOT/'文件校验清单.json').write_text(json.dumps({'files':files,'count':len(files)},ensure_ascii=False,indent=2),encoding='utf-8')
    selected.append(ROOT/'文件校验清单.json')
    archive=ROOT/'终稿与可复现程序_20261021.zip'
    with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        for p in selected:
            z.write(p,str(Path('终稿')/p.relative_to(ROOT)))
    with ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(selected)
        for file in files:
            content=z.read('终稿/'+file['path'])
            assert hashlib.sha256(content).hexdigest()==file['sha256']
    transport={'archive':archive.name,'sha256':sha(archive),'bytes':archive.stat().st_size,
               'files':len(selected),'CRC':'PASS'}
    (QA/'交付压缩包校验.json').write_text(json.dumps(transport,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':'PASS','document':str(ROOT/NAME),'document_sha256':sha(ROOT/NAME),**transport},ensure_ascii=False))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    ap=argparse.ArgumentParser();ap.add_argument('action',choices=['prepare','package'])
    args=ap.parse_args();prepare() if args.action=='prepare' else package()
