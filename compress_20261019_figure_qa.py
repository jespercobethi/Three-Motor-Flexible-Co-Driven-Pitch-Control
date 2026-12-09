from pathlib import Path
import os,sys,subprocess,json,concurrent.futures
BASE=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015')
ROOT=BASE/'五千字压缩与单栏图表_20261019/figures'
SKILL=Path('C:/Users/xuan1/.codex/skills/nature-figure/scripts')
env=os.environ.copy();env['PYTHONPATH']=str(BASE/'三审与单栏紧凑修订_20261016/qa_vendor');env['PYTHONUTF8']='1'
jobs=[]
for j in ('ateee','drive'):
    for n in range(1,7):
        pdf=ROOT/j/f'fig{n}.pdf'
        jobs.append(('font',pdf,[str(SKILL/'audit_pdf_text.py'),str(pdf),'--min-pt','6.5','--json']))
        jobs.append(('collision',pdf,[str(SKILL/'audit_figure_collisions.py'),str(pdf),'--json-out',str(pdf.with_suffix('.collision.json')),'--overlay-pdf',str(pdf.with_suffix('.collision.pdf')),'--json']))
        if n<3:jobs.append(('svg',pdf,[str(SKILL/'audit_svg_schematic.py'),str(pdf.with_suffix('.svg')),'--min-pt','6.5','--max-pt','7.6','--max-width-mm','80.1','--json']))
def go(job):
    kind,p,args=job
    cp=subprocess.run([sys.executable,*args],env=env,capture_output=True,text=True,encoding='utf8',errors='replace')
    log=p.with_suffix('.'+kind+'-audit.txt');log.write_text(cp.stdout+'\n'+cp.stderr,encoding='utf8')
    return {'kind':kind,'file':str(p),'exit_code':cp.returncode,'log':str(log)}
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(go,jobs))
(ROOT/'automated_QA.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps([{**a,'file':Path(a['file']).parent.name+'/'+Path(a['file']).name} for a in r if a['exit_code']],ensure_ascii=False))
