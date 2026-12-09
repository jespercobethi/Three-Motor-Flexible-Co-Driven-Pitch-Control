from __future__ import annotations
import hashlib
import json
import re
import shutil
from collections import Counter
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from docx import Document
from lxml import etree
from tces_round2_20261021 import ROOT,OUT,SOURCE,SOURCE_SHA,NUMBERED,GUIDE,canonical,prose,sha,compact


def main():
    original=Document(SOURCE);current=Document(OUT)
    proof=json.loads((ROOT/'对象保护与内容自检.json').read_text(encoding='utf-8'))
    render=json.loads((ROOT/'qa04'/'render_report.json').read_text(encoding='utf-8'))
    word=json.loads((ROOT/'qa04'/'word_export.json').read_text(encoding='utf-8-sig'))
    assert sha(SOURCE)==SOURCE_SHA
    assert sha(OUT)==word['document_sha256']==proof['output_sha256']
    assert render['pdf_pages']==render['page_pngs']==10
    assert word['math_objects']==248 and word['figures']==6 and word['table_count']==7
    assert not any(col['internal_gaps_over_45pt'] for p in render['page_summaries'] for col in p['columns'])
    assert [canonical(e) for e in original._element.xpath('.//w:object')]==[canonical(e) for e in current._element.xpath('.//w:object')]
    calls=[]
    for d in (original,current):
        result=[]
        for p in d.paragraphs:
            if prose(p)=='参考文献':break
            result.extend(re.findall(r'\[\d+(?:[,，]\d+)*\]',prose(p)))
        calls.append(result)
    assert calls[0]==calls[1] and len(calls[1])==23
    # Check that the newly supplied numbered text truly targets this mother file.
    supplied={int(m.group(1)):m.group(2) for line in NUMBERED.read_text(encoding='utf-8-sig').splitlines()
              if (m:=re.match(r'^\[P(\d+)\]\s*(.*)$',line))}
    mismatches=[]
    for n,p in enumerate(original.paragraphs,1):
        a=compact(prose(p));b=compact(re.sub('⟦.*?⟧','',supplied.get(n,'')))
        if b=='[图]':b=''
        if a!=b:mismatches.append({'P':n,'source':a,'numbered':b})
    assert len(supplied)==210 and not mismatches,mismatches[:3]
    package=ROOT/'复核资料_既有记录与统计脚本_20261021.zip'
    with ZipFile(package) as archive:
        assert archive.testzip() is None
        manifest=json.loads(archive.read('MANIFEST.json'))
        for item in manifest:
            assert hashlib.sha256(archive.read(item['file'])).hexdigest()==item['sha256']
    report=ROOT/'逐段修改说明与人工处理清单_20261021.md'
    body=report.read_text(encoding='utf-8')
    extra='''

## 最终自检与版面记录

| 项目 | 结果与位置 |
| --- | --- |
| N1主实验计时 | 通过。原P164、P167、P181与新表7使用同批N200口径，动态1.1445 ms、静态1.2868 ms，均对应test_039；删除92%表述。 |
| N2表内舍入 | 通过。新表7偏差耦合积分为0.0099 A·s；其余现有数值单元格保持原值。 |
| N3静态补充数据 | 通过。原P161三个数值及区间已经对照保存的PI40汇总，不改值、不新算区间。 |
| N4计时环境 | 部分完成。已明确批次关系、MATLAB版本及计时范围，历史CPU、系统、实际并发和预热记录仍缺，列入外部清单。 |
| 表号和图号 | 通过。表1至表7、图1至图6连续，原表号及英文Tab.引用顺延。 |
| 角度解释口径 | 通过。摘要及原P115、P122、P158、P180继续保留约0.02%、区间跨零和未作等效检验。 |
| 公式、图与引用 | 通过。原247个OMML及原OLE对象保持一致，新增1个无编号连续公式。6图图像字节、尺寸和顺序不变；23处红色上标文献标引内容及顺序不变。 |
| 字体和分栏 | 通过。原有样式文件、字体字号、四个节的分栏和页面几何保持不变；新增公式采用与原稿公式一致的Cambria Math，避免数学字形方框。 |
| 新增表2 | 通过。宽4365 dxa（约7.70 cm），表头黑体、表身宋体，西文Times New Roman，均7.5 pt；单栏三线表完整位于第5页右栏。 |
| 留白 | 通过Word原生10页PDF逐页核查。图3移至4.1首次联合引用之后，图4分析段排在对应图之前；仅解除原P134、P139的随下段绑定。参考文献原分页设置保留，未增加空白段落或改变图片尺寸。 |
| 术语与标记 | 通过。正文禁用词扫描无命中，没有“评审指出”或作者核对占位标记，仅保留一套文首英文摘要。 |

'''
    c=proof['counts']
    extra+=f"全文可见字符由{c['visible_characters_before']}变为{c['visible_characters_after']}，增幅{c['visible_change_percent']:.2f}%；中文汉字增幅{c['Han_change_percent']:.2f}%，均在2%以内。中文摘要由{c['CN_abstract_before']}变为{c['CN_abstract_after']}个非空白字符；英文摘要由{c['EN_abstract_words_before']}变为{c['EN_abstract_words_after']}词。\n\n"
    extra+='本轮新增数值只有0.0099、1.1445和1.2868，均有本次授权及保存CSV来源。已删除的6000、60001来自按方案删去的图6过程性记录说明，积分与控制时间口径仍在3.2、3.3节中。\n'
    if '## 最终自检与版面记录' in body:body=body.split('## 最终自检与版面记录')[0].rstrip()
    report.write_text(body+extra,encoding='utf-8')
    artifact='''# 第二轮审阅意见精修

设计和版式依据为输入的闭环文字修正稿Word副本与本轮修改意见，不套用通用文档主题。保留原模板字体、标题、页眉页脚、4个逻辑节、双栏流和6幅图尺寸。按作者明确回复选择计时分支A。只修订有现有材料支持的内容，不新运行仿真或bootstrap。

新表2为紧凑7.70 cm单栏三线表。原表2至6顺延。原247个公式对象保持原样，新增一个作者给定的无编号连续公式。极对数与图2只列人工处理清单，历史计时环境缺项在修改说明外部列明。

最终以qa04的Word 16.0原生PDF及120 dpi全部10页PNG完成视觉核查。LibreOffice和.NET SDK管线未就绪，因此未依赖这些路径。
'''
    (ROOT/'artifact.md').write_text(artifact,encoding='utf-8')
    scripts=ROOT/'scripts';scripts.mkdir(exist_ok=True)
    names=('tces_round2_20261021.py','tces_round2_render_20261021.py','tces_round2_word_export_20261021.ps1','tces_round2_finalize_20261021.py')
    for name in names:shutil.copy2(Path(__file__).parent/name,scripts/name)
    with ZipFile(ROOT/'本轮修改与核验脚本_20261021.zip','w',compression=ZIP_DEFLATED) as archive:
        for name in names:archive.write(scripts/name,name)
    final={'result':'PASS','source_sha256':SOURCE_SHA,'output_sha256':sha(OUT),'pdf_pages':10,
        'visual_QA_pages':list(range(1,11)),'math_original_unchanged':247,'math_added':1,
        'figures_unchanged':6,'tables':7,'red_citations_unchanged':23,'styles_and_sections_unchanged':True,
        'only_two_keep_next_flags_changed':[134,139],'supplied_numbered_text_matches_all_210_paragraphs':True,
        'archive_CRC_and_manifest_verified':True,'archived_existing_files':len(manifest),
        'timing_branch':'A','missing_historical_environment':['CPU','OS','actual concurrent workload','warm-up rules'],
        'new_simulations':0,'new_bootstraps':0,'counts':c,
        'deliverables':[{'path':str(p),'sha256':sha(p),'bytes':p.stat().st_size} for p in (OUT,report,package)]}
    (ROOT/'最终交付核验_20261021.json').write_text(json.dumps(final,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'result':'PASS','pages':10,'counts':c,'deliverables':final['deliverables']},ensure_ascii=False,indent=2))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    main()
