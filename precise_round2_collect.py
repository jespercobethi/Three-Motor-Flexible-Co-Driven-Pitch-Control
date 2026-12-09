from precise_round2_inventory import ROOT
from pathlib import Path
import json,hashlib
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
lock=[]
for code in ('ateee','drive'):
    for n in (1,2,3):
        stem=ROOT/'reviews'/code/f'R{n}'
        md=stem.with_suffix('.md');js=stem.with_suffix('.json')
        assert md.exists() and js.exists()
        d=json.loads(js.read_text(encoding='utf-8-sig'))
        lock.append({'journal':code,'reviewer':n,'md':str(md),'md_sha256':sha(md),'json':str(js),'json_sha256':sha(js)})
        print('\n'+code+' R'+str(n))
        print(json.dumps(d,ensure_ascii=False,indent=2))
(ROOT/'reviews/frozen_reports_manifest.json').write_text(json.dumps(lock,ensure_ascii=False,indent=2),encoding='utf8')
