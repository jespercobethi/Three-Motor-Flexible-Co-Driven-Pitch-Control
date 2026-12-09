"""Post-review production corrections, with a traceable content delta."""
from precise_round2_inventory import ROOT,NS,xp,stream
from precise_round2_edit import H,canon,update
from pathlib import Path
from io import BytesIO
import json,re,hashlib,zipfile
from docx import Document
from docx.oxml.ns import qn

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
records=[]
for code,journal in [('ateee','电工电能新技术'),('drive','电气传动')]:
    src=ROOT/'packets'/code/'manuscript.docx';doc=Document(src)
    before=__import__('lxml').etree.fromstring(doc._element.xml.encode())
    manifest=json.loads((ROOT/f'{code}_revision_verification.json').read_text(encoding='utf8'))
    body_indices=[c['paragraph']-1 for c in manifest['changes'] if not c['request'].startswith(('1 ','4','5 '))]
    for i,p in enumerate(doc.paragraphs):
        ss=stream(p)[0]
        if '失败取无穷大' in ss or '时速度范围收缩至' in ss:body_indices.append(i)
    body_indices=sorted(set(body_indices))
    style_changes=[];word_changes=[]
    for i in body_indices:
        p=doc.paragraphs[i];s=stream(p)[0]
        if '前周期投影前的主轴分配比例' in s:
            new=s.replace('前周期投影前的主轴分配比例','前周期主轴投影前转矩指令')
            update(p,new)
            word_changes.append({'paragraph':i+1,'before':'前周期投影前的主轴分配比例','after':'前周期主轴投影前转矩指令','reason':'Frozen source step.m assigns s.master_previous=U(1), a torque command in N·m.'})
        s=stream(p)[0]
        if '失败取无穷大' in s:
            update(p,s.replace('失败取无穷大','数值计算失败取无穷大'))
            word_changes.append({'paragraph':i+1,'before':'失败取无穷大','after':'数值计算失败取无穷大','reason':'AUD-11. Finite physical violations retain the +100 penalty in Eq.(19). Numerical failure is distinguished.'})
        s=stream(p)[0]
        if '时速度范围收缩至' in s:
            update(p,s.replace('时速度范围收缩至','时目标速度范围收缩至'))
            word_changes.append({'paragraph':i+1,'before':'时速度范围收缩至','after':'时目标速度范围收缩至','reason':'AUD-09. Eq.(8) directly bounds the target speed, not the instantaneous rate-limited state.'})
        s=stream(p)[0]
        if '随后将候选范围扩展为' in s:
            new=s.replace('随后将候选范围扩展为','另用独立的四样本训练批次，将候选值向低增益侧调整为')
            new=new.replace('但保留反算抗积分饱和状态，形成零增益抗饱和分配。','但保留反算抗积分饱和状态，形成零增益抗饱和分配。两轮训练样本不同，零增益选择仅按后一批次及其候选集合解释。')
            update(p,new)
            word_changes.append({'paragraph':i+1,'before':s,'after':new,'reason':'AUD-12/13. Frozen phase94/95 seed manifests prove distinct training batches; this is not a same-data nested-grid comparison.'})
        for r in p.runs:
            if re.search('[\u4e00-\u9fff]',r.text):
                if r.italic or r.bold:style_changes.append({'paragraph':i+1,'text':r.text,'italic_before':r.italic,'bold_before':r.bold})
                r.italic=False;r.bold=False
            elif re.fullmatch(r'\[\d+(?:,\d+)*\]',r.text):
                r.italic=False;r.bold=False
    target=ROOT/f'三电机共驱叶片变桨协调控制仿真研究_{journal}_六项意见文字修订稿_20261020.docx'
    buf=BytesIO();doc.save(buf)
    with zipfile.ZipFile(src) as a,zipfile.ZipFile(BytesIO(buf.getvalue())) as b,zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as out:
        for member in a.infolist():out.writestr(member,b.read('word/document.xml') if member.filename=='word/document.xml' else a.read(member.filename))
    check=Document(target);after=__import__('lxml').etree.fromstring(check._element.xml.encode())
    for path in ('.//m:oMath','.//w:drawing','.//w:tbl','.//w:sectPr','.//w:pPr','.//w:object'):
        assert [canon(x) for x in xp(before,path)]==[canon(x) for x in xp(after,path)]
    changed_pids={x['paragraph'] for x in word_changes}
    for index,(a,b) in enumerate(zip(Document(src).paragraphs,check.paragraphs),1):
        ta,tb=stream(a)[0],stream(b)[0]
        if index not in changed_pids:assert ta==tb
    cit=H['citation_audit'](after,__import__('lxml').etree.fromstring(check.styles.element.xml.encode()))
    assert all(c['red'] and c['times_new_roman'] and c['superscript'] for c in cit)
    assert len(word_changes)==4
    records.append({'journal':journal,'code':code,'reviewed_docx_sha256':sha(src),'final_docx':str(target),'final_docx_sha256':sha(target),'post_review_word_changes':word_changes,'post_review_style_changes':style_changes,'protected_OMML_geometry_structure_pPr_identical':True,'citations':cit})
(ROOT/'post_review_production_changes_20261020.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps([{'journal':r['journal'],'word_corrections':len(r['post_review_word_changes']),'italic_or_bold_runs_normalized':len(r['post_review_style_changes']),'final_docx':r['final_docx']} for r in records],ensure_ascii=False))
