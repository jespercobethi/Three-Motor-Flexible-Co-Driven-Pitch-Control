from tces_revision_20261020_context import ROOT
from pathlib import Path
import subprocess,sys,os,json
S=Path('C:/Users/xuan1/.codex/skills/nature-figure/scripts')
env=os.environ.copy();env['PYTHONPATH']='D:/Three motors journal/paper/template_format_20261013/电气传动模板版/三次审阅与图件精修_20261015/tools/figure_vendor'+os.pathsep+str(ROOT/'plot_runtime');env['PYTHONIOENCODING']='utf-8'
tasks=[('source',[str(S/'validate_figure.py'),'tces_revision_20261020_figures.py','--backend','python','--json'])]
for n in (5,6):
 pdf=ROOT/f'figures/fig{n}.pdf'
 tasks.extend([(f'fig{n}.text',[str(S/'audit_pdf_text.py'),str(pdf),'--min-pt','5','--json']),
 (f'fig{n}.collision',[str(S/'audit_figure_collisions.py'),str(pdf),'--json-out',str(ROOT/f'figures/fig{n}.collisions.json'),'--overlay-pdf',str(ROOT/f'figures/fig{n}.collision-overlay.pdf'),'--json'])])
for name,args in tasks:
 r=subprocess.run([sys.executable]+args,env=env,capture_output=True,text=True,encoding='utf8')
 (ROOT/f'figures/{name}.audit.txt').write_text(r.stdout+r.stderr,encoding='utf8')
 print(name,'exit',r.returncode,r.stdout[:1300],r.stderr[:500])
