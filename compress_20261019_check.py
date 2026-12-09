from pathlib import Path
from collections import Counter
import json,re,hashlib,zipfile,sys
from lxml import etree
from docx import Document
from docx.oxml.ns import qn
from compress_20261019_build import ROOT,INV,TEXT,CAPTIONS,TARGETS,H,model,canon,norm,text,xp

NUMBERED=Path('C:/Users/xuan1/Downloads/files/母稿编号文本_电工电能新技术稿_20261019.txt')
raw=NUMBERED.read_text(encoding='utf8')
rawpid={m[1]:m[2].strip() for m in re.finditer(r'^\[(P\d+)\]\s*(.*?)(?=^\[P\d+\]|\Z)',raw,re.M|re.S)}
mathexp={}
old=Document(INV['电工电能新技术']['file'])
for rr in INV['电工电能新技术']['paragraphs']:
    if rr['pid'] not in rawpid:continue
    formulas=re.findall(r'⟦(.*?)⟧',rawpid[rr['pid']].split('[表格')[0],re.S)
    nodes=xp(old.paragraphs[rr['index']]._p,'.//m:oMath')
    assert len(formulas)==len(nodes),(rr['pid'],len(formulas),len(nodes))
    for node,expr in zip(nodes,formulas):mathexp[canon(node)]=expr

def xml_text(el):
    out=''
    for ch in el:
        if ch.tag==qn('m:oMath'):out+='⟦'+mathexp.get(canon(ch),text(ch))+'⟧'
        elif ch.tag==qn('w:r'):
            for x in ch:
                if x.tag==qn('w:t'):out+=x.text or ''
                elif x.tag==qn('w:br'):out+='\n'
                elif x.tag==qn('w:tab'):out+='\t'
        elif ch.tag not in (qn('w:pPr'),qn('w:rPr')):out+=xml_text(ch)
    return out

def toks(s):
    # Same coverage rule as the supplied plan, avoiding cross-line grouping.
    return {re.sub(r'[ \u00a0\u202f]','',v) for v in re.findall(r'\d+(?:[ \u00a0\u202f]\d{3})*(?:\.\d+(?:[ \u00a0\u202f]\d{3})*)?',s)}

results=[]
for journal,code in [('电工电能新技术','ateee'),('电气传动','drive')]:
    file=next(ROOT.glob('*_'+journal+'_五千字*.docx'));doc=Document(file);lines=[];tn=0
    for child in doc._element.body:
        if child.tag==qn('w:p'):
            value=xml_text(child)
            if xp(child,'.//w:drawing'):value='[图]'
            if value:lines.append(value)
        elif child.tag==qn('w:tbl'):
            tn+=1;lines.append(f'[表格{tn} 开始]')
            for row in child.findall(qn('w:tr')):
                lines.append('| '+' | '.join(xml_text(c).replace('\n',' / ') for c in row.findall(qn('w:tc')))+' |')
            lines.append(f'[表格{tn} 结束]')
    full='\n'.join(lines)
    txt=ROOT/f'压缩全文_{journal}_20261019.txt';txt.write_text(full,encoding='utf8')
    # Count exactly the narrative map: exclude titles, caption/note material,
    # formula tokens, abstracts, references and every author placeholder.
    sec=None;counts={};original_counts={}
    for rr in INV['电工电能新技术']['paragraphs']:
        pid=rr['pid'];s=rr['stream'];m=re.match(r'^(\d(?:\.\d)?)\s{2}',s)
        if m:sec=m[1];continue
        if pid=='P173':break
        if sec not in TARGETS or rr['image'] or pid in CAPTIONS or re.match(r'^(?:(?:图|表)\d+\s{2}|Fig\.|Tab\.|注：)',s):continue
        now=TEXT.get(pid,s)
        clean=lambda v:re.sub(r'⟪M\d+⟫|【待作者[^】]*】','',v)
        original_counts[sec]=original_counts.get(sec,0)+len(re.findall('[\u4e00-\u9fff]',clean(s)))
        counts[sec]=counts.get(sec,0)+len(re.findall('[\u4e00-\u9fff]',clean(now)))
    # Numbers audited in prose and tables plus the unchanged equation objects.
    source_all=Document(INV[journal]['file'])
    old_tokens=toks('\n'.join(xml_text(p) for p in xp(source_all._element,'.//w:p')))
    new_tokens=toks('\n'.join(xml_text(p) for p in xp(doc._element,'.//w:p')))
    missing=sorted(old_tokens-new_tokens);added=sorted(new_tokens-old_tokens)
    # Retained sources independently verify the original source input hashes.
    source_ok=hashlib.sha256(Path(INV[journal]['file']).read_bytes()).hexdigest()==INV[journal]['sha256']
    body_text='\n'.join(TEXT.values())
    ref_order=[]
    for match in re.finditer(r'\[(\d+(?:,\d+)*)\]',body_text):
        for item in match[1].split(','):
            n=int(item)
            if n not in ref_order:ref_order.append(n)
    labels=[int(m[1]) for p in doc.paragraphs if len(xp(p._p,'.//m:oMath'))==1 for m in [re.fullmatch(r'\s*[（(](\d+)[）)]\s*',p.text)] if m]
    figs=[int(m[1]) for p in doc.paragraphs for m in [re.match(r'^图(\d+)\s{2}',p.text)] if m]
    tabs=[int(m[1]) for p in doc.paragraphs for m in [re.match(r'^表(\d+)\s{2}',p.text)] if m]
    abstract=next(p.text for p in doc.paragraphs if p.text.startswith('摘要：'))
    abs_ch=len(re.findall('[\u4e00-\u9fff]',abstract.replace('摘要：','')))
    # Classify the hard-rule exceptions rather than silently changing symbols,
    # placeholder text or protected abstracts/reference titles.
    forbidden={term:[pid for pid,v in TEXT.items() if term in re.sub(r'【待作者[^】]*】','',v)] for term in ['证实','显著','优于','等效','力矩','份额','回算','记忆','消融','迟报','高需求','本稿']}
    result={'journal':journal,'docx':str(file),'text':str(txt),'original_body_han':sum(original_counts.values()),'body_han':sum(counts.values()),'section_counts':counts,'section_targets':TARGETS,'per_section_within_8pct':all(abs(counts[k]/TARGETS[k]-1)<=.08 for k in TARGETS),'numeric_missing':missing,'numeric_added':added,'first_citation_order':ref_order,'equation_labels':labels,'figure_labels':figs,'table_labels':tabs,'abstract_han':abs_ch,'source_file_unchanged':source_ok,'forbidden_scan':forbidden}
    results.append(result)
    print(json.dumps({k:result[k] for k in ('journal','body_han','per_section_within_8pct','numeric_missing','numeric_added','abstract_han','equation_labels','figure_labels','table_labels')},ensure_ascii=False))
(ROOT/'content_QA.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
