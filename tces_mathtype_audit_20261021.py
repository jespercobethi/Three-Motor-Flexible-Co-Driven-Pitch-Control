from __future__ import annotations
import argparse
import ctypes as C
import hashlib
import importlib.util
import json
import re
import shutil
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
from PIL import Image, ImageDraw

from tces_symbols_environment_20261021 import ROOT,OUT as SOURCE

TARGET=Path(r'D:/Three motors journal/paper/template_format_20261013/电气传动模板版/MathType公式_20261014')
OLD_WORK=Path(r'C:/Users/xuan1/Documents/ChatGPT/三电机驱动/mathtype_20261014_work')
WORK=ROOT/'MathType核对'
STAGE=WORK/'staging'
NATIVE_WORK=WORK/'native'
SPEC=importlib.util.spec_from_file_location('original_math_export',OLD_WORK/'export_equations.py')
MT=importlib.util.module_from_spec(SPEC);SPEC.loader.exec_module(MT)
TRANSLATOR=Path(r'E:/Mathtype/Translators/MathML2 (namespace attr).tdl')
NS={'m':'http://www.w3.org/1998/Math/MathML'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def decode_eps(path):
    data=path.read_bytes();source=data.decode('latin1')
    match=re.search(r'%MathType!MTEF![^\r\n]*\r?\n(.*?)!([0-9a-fA-F]+)!',source,re.S)
    assert match,('No embedded MTEF',path.name)
    payload=''.join(re.sub(r'^\s*%\s*','',line).strip() for line in match[1].splitlines())
    alphabet='abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789+-'
    accum=0;bits=0;raw=bytearray()
    for char in payload:
        assert char in alphabet,(path.name,char)
        accum|=alphabet.index(char)<<bits;bits+=6
        while bits>=8:raw.append(accum&255);accum>>=8;bits-=8
    raw=bytes(raw)
    assert raw[:5]==b'\x05\x01\x00\x07\x08'
    assert (sum(raw)&65535)==int(match[2],16),('MTEF checksum',path.name)
    return raw


def normalize_input(root):
    for node in root.iter():
        if node.text:
            if E.QName(node).localname=='mi' and node.text=='ℱ':
                node.text='F';node.set('mathvariant','script')
            elif E.QName(node).localname=='mo' and node.text=='-':node.text='−'
    return root


def normtext(s):
    s=s.replace('ℱ','\ueffe')
    s=unicodedata.normalize('NFKC',s).replace('\ueffe','ℱ')
    s=s.replace('-','−').replace('∗','*').replace('∥','‖')
    return ''.join(c for c in s if not c.isspace() and c not in '\u2061\u2062\u2063\u200b')


def flat(node,variant=None):
    tag=E.QName(node).localname;variant=node.get('mathvariant',variant)
    if tag in ('mspace','annotation','annotation-xml'):return ''
    if tag=='mfenced':
        sep=node.get('separators',',')
        return node.get('open','(')+sep.join(flat(c,variant) for c in node)+node.get('close',')')
    if tag=='mfrac':return 'frac('+flat(node[0],variant)+','+flat(node[1],variant)+')'
    if tag=='msqrt':return 'sqrt('+''.join(flat(c,variant) for c in node)+')'
    if tag=='mroot':return 'root('+','.join(flat(c,variant) for c in node)+')'
    if len(node):return ''.join(flat(c,variant) for c in node)
    t=node.text or ''
    if tag in ('mi','mtext') and t=='F' and variant in ('script','bold-script'):t='ℱ'
    return normtext(t)


def critical_structures(node):
    tags=Counter(E.QName(x).localname for x in node.iter())
    return {k:tags[k] for k in ('mfrac','msqrt','mroot','mover')}


def translate(engine,native,destination):
    engine.check(engine.mt.MTXFormReset(),'Translation reset')
    engine.check(engine.mt.MTXFormSetTranslator(0,TRANSLATOR.name.encode('mbcs')),'Translator selection')
    src=C.create_string_buffer(native);dst=C.create_string_buffer(1024*1024);dims=C.create_string_buffer(128)
    # Use an allocated local output buffer and a non-null empty pathname.
    # The installed MT6 bridge does not reliably support file TEXT output.
    engine.check(engine.mt.MTXFormEqn(-3,4,src,len(native),-3,7,dst,len(dst),b'',dims),'MathML memory translation')
    length=engine.mt.MTXFormGetStatus(-1);assert 0<length<=len(dst)
    text=dst.raw[:length].rstrip(b'\0').decode('utf-8')
    E.fromstring(text.encode('utf-8'))
    destination.write_text(text,encoding='utf-8')
    return text


def math_root(content):
    root=E.Element('{'+MT.MML+'}math',nsmap={None:MT.MML},display='block');root.append(content)
    return root


def extract():
    with ZipFile(SOURCE) as archive:root=E.fromstring(archive.read('word/document.xml'))
    equations=[]
    for i,p in enumerate(root.xpath('//w:body//w:p',namespaces=MT.NS),1):
        text=''.join(p.xpath('.//w:t/text()',namespaces=MT.NS)).strip()
        number=re.fullmatch(r'[（(](\d+)[）)]',text)
        if not number:continue
        math=p.xpath('.//m:oMath',namespaces=MT.NS);assert len(math)==1
        value=math_root(MT.convert(math[0]))
        value=normalize_input(value)
        equations.append({'number':int(number[1]),'paragraph':i,'mathml':E.tostring(value,encoding='unicode'),
            'source_omml_sha256':hashlib.sha256(E.tostring(math[0],method='c14n',exclusive=True)).hexdigest()})
    assert [x['number'] for x in equations]==list(range(1,21))
    inline=next(p for p in root.xpath('//w:body//w:p',namespaces=MT.NS)
                if ''.join(p.xpath('.//w:t/text()',namespaces=MT.NS)).startswith('式中帽号表示估计值'))
    inline=math_root(MT.convert(inline.xpath('.//m:oMath',namespaces=MT.NS)[0]))
    return equations,normalize_input(inline)


def prepare():
    for directory in (WORK,STAGE,NATIVE_WORK,WORK/'previews',WORK/'old_readback',WORK/'new_readback'):
        directory.mkdir(parents=True,exist_ok=True)
    original=json.loads((OLD_WORK/'manifest.json').read_text(encoding='utf-8'))
    old_by={r['number']:r for r in original['equations']}
    assert sorted(int(p.stem) for p in TARGET.glob('*.eps'))==list(range(1,21))
    equations,inline=extract();records=[]
    manifest={'source':str(SOURCE),'source_sha256':sha(SOURCE),'target':str(TARGET),'mode':'staged verification before publishing',
        'MathType':'7.8 native OLE and MT6 API','started_UTC':datetime.now(timezone.utc).isoformat(),
        'scientific_scope':'与当前论文公式编号和内容对应，不把格式核验作为全闭环稳定性证明。',
        'equations':records,'new_simulations':0,'new_statistics':0}
    engine=MT.NativeMathType()
    try:
        # Initialize the actual equation OLE server before requesting translations.
        engine.mtef(equations[0]['mathml'],NATIVE_WORK/'initialize_equation1.ole')
        for record in equations:
            n=record['number'];before=TARGET/f'{n}.eps';raw=decode_eps(before)
            cache=(OLD_WORK/f'{n}.mtef').read_bytes()
            assert raw==cache and sha(before)==old_by[n]['sha256'],('Original equation changed',n)
            oldxml=translate(engine,raw,WORK/'old_readback'/f'{n}.mml')
            expected=E.fromstring(record['mathml'].encode())
            (NATIVE_WORK/f'{n}.mml').write_text(record['mathml'],encoding='utf-8')
            native=engine.mtef(record['mathml'],NATIVE_WORK/f'{n}.ole')
            (NATIVE_WORK/f'{n}.mtef').write_bytes(native)
            eps=STAGE/f'{n}.eps';engine.export(native,eps,10)
            decoded=decode_eps(eps);assert decoded==native
            engine.export(decoded,WORK/'previews'/f'{n}.gif',9)
            readback=translate(engine,decoded,WORK/'new_readback'/f'{n}.mml')
            observed=E.fromstring(readback.encode('utf-8'))
            lexical_equal=flat(expected)==flat(observed)
            source_critical=critical_structures(expected);readback_critical=critical_structures(observed)
            rec={**record,'before_sha256':sha(before),'after_sha256':sha(eps),
                'old_embedded_checksum_valid':True,'new_embedded_checksum_valid':True,
                'old_MTEF_matches_original_record':True,'new_MTEF_bytes':len(decoded),
                'source_text_normalized':flat(expected),'new_readback_text_normalized':flat(observed),
                'readback_lexical_match':lexical_equal,'source_critical_structures':source_critical,
                'readback_critical_structures':readback_critical,'critical_structure_match':source_critical==readback_critical,
                'old_readback_text_normalized':flat(E.fromstring(oldxml.encode('utf-8')))}
            rec['content_change']=rec['old_readback_text_normalized']!=rec['new_readback_text_normalized']
            rec['status']='PASS' if lexical_equal and source_critical==readback_critical else 'REVIEW'
            records.append(rec)
            (WORK/'audit_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
            print(f'Equation {n:02d}: {rec["status"]}; MTEF checksums valid',flush=True)
        inml=E.tostring(inline,encoding='unicode')
        native=engine.mtef(inml,NATIVE_WORK/'inline_continuous.ole')
        additional=STAGE/'未编号行内公式';additional.mkdir(exist_ok=True)
        engine.export(native,additional/'连续重构器.eps',10)
        engine.export(native,WORK/'previews/inline_continuous.gif',9)
        back=translate(engine,decode_eps(additional/'连续重构器.eps'),WORK/'new_readback/inline_continuous.mml')
        manifest['unnumbered_formula']={'file':'未编号行内公式/连续重构器.eps','source':inml,
            'readback_lexical_match':flat(inline)==flat(E.fromstring(back.encode('utf-8'))),
            'sha256':sha(additional/'连续重构器.eps')}
    finally:engine.close()
    manifest['completed_UTC']=datetime.now(timezone.utc).isoformat()
    manifest['review_required']=[r['number'] for r in records if r['status']!='PASS']
    manifest['source_unchanged_during_export']=sha(SOURCE)==manifest['source_sha256']
    assert manifest['source_unchanged_during_export']
    (WORK/'audit_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    # Equation 2 must contain three n_p pole-pair factors in the actual readback.
    node=E.fromstring((WORK/'new_readback/2.mml').read_bytes())
    found=[e for e in node.iter() if E.QName(e).localname=='msub' and len(e)==2 and flat(e[0])=='n' and flat(e[1])=='p']
    assert len(found)==3,('n_p in actual MathType output',len(found))
    for start in range(1,21,5):
        chosen=list(range(start,min(start+5,21)))
        sizes=[]
        for n in chosen:
            with Image.open(WORK/'previews'/f'{n}.gif') as im:sizes.append((im.width,im.height))
        width=max(850,max(x[0] for x in sizes)+30)
        height=sum(max(70,h+30) for _,h in sizes)
        canvas=Image.new('RGB',(width,height),'white');draw=ImageDraw.Draw(canvas);top=0
        for n,(_,h) in zip(chosen,sizes):
            with Image.open(WORK/'previews'/f'{n}.gif') as im:
                rgba=im.convert('RGBA');bg=Image.new('RGBA',rgba.size,'white');bg.alpha_composite(rgba)
                canvas.paste(bg.convert('RGB'),(20,top+22))
            draw.text((5,top+4),f'({n})',fill='black');top+=max(70,h+30)
        canvas.save(WORK/f'equations_{start:02d}_{chosen[-1]:02d}.png')
    print(json.dumps({'review_required':manifest['review_required'],'inline_match':manifest['unnumbered_formula']['readback_lexical_match']},ensure_ascii=False),flush=True)


def publish():
    manifest=json.loads((WORK/'audit_manifest.json').read_text(encoding='utf-8'))
    assert not manifest['review_required'],manifest['review_required']
    assert manifest['unnumbered_formula']['readback_lexical_match']
    assert sha(SOURCE)==manifest['source_sha256']
    backup=TARGET/'修订前备份_20261021'
    target_resolved=TARGET.resolve();backup_resolved=backup.resolve()
    assert backup_resolved.is_relative_to(target_resolved) and backup_resolved!=target_resolved
    for r in manifest['equations']:
        assert sha(TARGET/f'{r["number"]}.eps')==r['before_sha256'],('Folder edited during audit',r['number'])
    backup.mkdir(exist_ok=True)
    for r in manifest['equations']:
        filename=f'{r["number"]}.eps';old=TARGET/filename;bak=backup/filename
        if bak.exists():assert sha(bak)==r['before_sha256']
        else:shutil.copy2(old,bak)
        shutil.copy2(STAGE/filename,old)
        assert sha(old)==r['after_sha256']
    additional=TARGET/'未编号行内公式';additional.mkdir(exist_ok=True)
    shutil.copy2(STAGE/'未编号行内公式/连续重构器.eps',additional/'连续重构器.eps')
    manifest['published_UTC']=datetime.now(timezone.utc).isoformat();manifest['backup_folder']=str(backup)
    manifest['target_verified_count']=20
    (WORK/'audit_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (TARGET/'公式核对记录_20261021.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    with ZipFile(ROOT/'MathType公式_与最新稿对应_20261021.zip','w',compression=8) as archive:
        for n in range(1,21):archive.write(TARGET/f'{n}.eps',f'{n}.eps')
        archive.write(additional/'连续重构器.eps','未编号行内公式/连续重构器.eps')
        archive.write(WORK/'audit_manifest.json','公式核对记录.json')
        for r in manifest['equations']:
            n=r['number'];archive.write(WORK/'new_readback'/f'{n}.mml',f'MathML回读/{n}.mml')
    print(json.dumps({'published':20,'backup':str(backup),'zip':str(ROOT/'MathType公式_与最新稿对应_20261021.zip')},ensure_ascii=False),flush=True)


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['prepare','publish']);args=parser.parse_args()
    prepare() if args.command=='prepare' else publish()
