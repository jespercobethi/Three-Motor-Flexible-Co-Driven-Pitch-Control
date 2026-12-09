from precise_round2_inventory import ROOT,BASE,NS,xp,stream
from docx import Document
from docx.oxml.ns import qn
from pathlib import Path
import json,re,shutil,hashlib,zipfile
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
EVIDENCE=[
 'source/+baselines/step.m','source/+baselines/projected_step.m','source/+pitch/parameters.m','source/+study/candidate.m',
 'source/+coord/allocate_observer_pi.m','run_phase94_candidate.m','run_phase95_candidate.m',
 'results/s6_observer_pi_full_20261008_171009_307/candidate_grid.csv',
 'results/s6_observer_pi_full_20261008_171009_307/selection.csv',
 'results/s95_pi_lowerbound_full_20261008_174230_216/candidate_grid.csv',
 'results/s95_pi_lowerbound_full_20261008_174230_216/selection.csv']
COMMON=('本轮审查对象为同一研究的两刊文字修订稿，各评审仅收到其目标期刊对应版本。使用nature-reviewer的独立审阅与证据锚定方法，Nature五项评价轴是分析工具，不是目标期刊硬性门槛。'
 '评价原创性、领域意义、技术有效性、专业及相邻领域可读性，并区分仿真研究结论和工程应用证据。'
 '只依本包文件作审查；没有提供完整的所有逐轨迹原始结果与实物试验材料。不得据此虚构实物试验要求或成功录用概率。'
 '原文中的作者待补标记也是稿件内容，可据其所在段落判断证据范围。包外旧审稿、作者改稿记录及其他评审报告均不属于本包。')
BRIEFS={1:'优先审查技术有效性、模型、推导、控制结构、约束及实验可复核性。仍简要覆盖其余四轴。',
2:'优先审查原创性、领域意义、最近工作区分和实验比较能支持的贡献范围。仍简要覆盖其余三轴。',
3:'优先审查证据呈现、面向目标期刊读者的可读性、图表及投稿准备程度。仍覆盖技术有效性与原创性。'}
RULES=('以中文输出Reviewer报告，遵照nature-reviewer的Review setup、Overall assessment、Who would be interested、Major strengths、Major Concerns、Minor Comments、Technical failings、五评价轴、Recommendation posture。'
 '每个Major列Concern ID、Severity Major、Blocking Yes/No、Axis、Claim pointer、Evidence pointer、Concern、Why it matters、Resolution test。'
 '每个Minor列Concern ID、Severity Minor、Affected element、Evidence pointer、Issue、Required correction。'
 '使用R1-M1/R1-m1等本评审编号。无问题的层级说明未发现，不凑配额。术语/局部呈现问题默认Minor，只有影响中心证据才可Major/Blocking。'
 '不能声称真实编辑决定、不能虚构身份或实验；不要与其他评审交流。报告一般叙述避免用冒号或破折号串接句子，必要的公式、ID、引用与机器可读键可保留。'
 '另写同名JSON，包含journal、reviewer、recommendation、strengths列表、major/minor列表、axes对象。major条目至少含id,issue_key,blocking,axis,claim_pointer,evidence_pointer,concern,resolution_test；minor含id,issue_key,axis,evidence_pointer,issue,required_correction。完成后保存并停止，不再修改。')
if __name__=='__main__':
    paths={}
    for code,j in [('ateee','电工电能新技术'),('drive','电气传动')]:
        packet=ROOT/'packets'/code;packet.mkdir(parents=True,exist_ok=True)
        (ROOT/'reviews'/code).mkdir(parents=True,exist_ok=True)
        file=next(ROOT.glob('*_'+j+'_六项*.docx'))
        shutil.copy2(file,packet/'manuscript.docx');shutil.copy2(ROOT/f'qa_{code}/preview.pdf',packet/'manuscript.pdf')
        shutil.copytree(ROOT/f'qa_{code}/pages100',packet/'pages100',dirs_exist_ok=True)
        d=Document(file);blocks=[];cnt=0;tn=0
        for ch in d._element.body:
            if ch.tag==qn('w:p'):
                cnt+=1
                s='';maths=[]
                for el in ch:
                    if el.tag in (qn('m:oMath'),qn('m:oMathPara')):
                        s+='⟦'+''.join(xp(el,'.//m:t/text()'))+'⟧'
                    elif el.tag!=qn('w:pPr'):s+=''.join(xp(el,'.//w:t/text()'))
                if xp(ch,'.//w:drawing'):s+='[图像对象，见figure资源及PDF]'
                blocks.append(f'[P{cnt:03}] {s}')
            elif ch.tag==qn('w:tbl'):
                tn+=1;blocks.append(f'[表格{tn}开始]')
                for row in ch.findall(qn('w:tr')):
                    blocks.append('| '+' | '.join(''.join(xp(c,'.//w:t/text()|.//m:t/text()')) for c in row.findall(qn('w:tc')))+' |')
                blocks.append(f'[表格{tn}结束]')
        (packet/'manuscript_numbered.txt').write_text('\n'.join(blocks),encoding='utf8')
        (packet/'figures').mkdir(exist_ok=True)
        with zipfile.ZipFile(file) as z:
            for n,p in enumerate([p for p in d.paragraphs if xp(p._p,'.//w:drawing')],1):
                ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
                el=__import__('lxml').etree.XPath('.//a:blip',namespaces=ns)(p._p)[0]
                rid=el.get(qn('r:embed'));part=d.part.related_parts[rid]
                (packet/'figures'/f'figure{n}.png').write_bytes(z.read(str(part.partname).lstrip('/')))
        for rel in EVIDENCE:
            src=Path('D:/Three motors journal')/rel
            target=packet/'frozen_sources'/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,target)
        policy=packet/'journal_sources';policy.mkdir(exist_ok=True)
        for p in (ROOT/'journal_sources').glob('*'):shutil.copy2(p,policy/p.name)
        criterion=('目标期刊为《电工电能新技术》。本次从官网重新下载规范稿件要求及投稿指南，字节哈希与2026-10-17官方副本相同，见source_manifest。评估应以电气工程及新能源专业研究的创新、可靠性和表达为准。正文后置英文、名义参数依据、参考文献官方英译及数据提交等需依附件实际内容核对。' if code=='ateee' else
          '目标期刊为《电气传动》。2026-10-19访问官网投稿须知，范围涵盖电气传动、电机控制及新能源，强调科学性、创新性和数据可靠。指南要求DOC/DOCX、模板排版、MathType公式及清晰黑白图样，题目建议不超过20字、正文建议不超过12000字、摘要150至300字、关键词3至8个。该网页未将实物实验列为所有仿真稿的统一硬性条件。原文网址 https://www.au365.cn/magazine/tgzn/type/1.html 。')
        readme=f'# 不可变审稿包\n\n目标期刊 {j}\n\n{COMMON}\n\n{criterion}\n\n正文定位使用manuscript_numbered.txt的P编号与原节/图/表/式号。公式线性抽取可能丢失分式、帽号、导数与上下标，应以DOCX原公式和PDF显示为准。\n\n冻结源代码和候选CSV为只读佐证，不执行仿真或再整定。它们用于比较方法/参数与稿件的一致性，不代替独立重现所有结果。\n\n官方资料与所列文献的外部真实性核验边界需明确，不能从题名推断未读全文的算法细节。\n'
        (packet/'README.md').write_text(readme,encoding='utf8')
        files={str(p.relative_to(packet)):sha(p) for p in packet.rglob('*') if p.is_file()}
        (packet/'manifest.json').write_text(json.dumps(files,ensure_ascii=False,indent=2),encoding='utf8')
        paths[code]=str(packet)
    (ROOT/'reviewer_briefs.json').write_text(json.dumps({'briefs':BRIEFS,'common_rules':RULES,'packets':paths},ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps(paths,ensure_ascii=False))
