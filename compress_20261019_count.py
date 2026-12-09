from compress_20261019_inventory import ROOT
from compress_20261019_prose import TEXT,CAPTIONS,TARGETS
import json,re
inv=json.loads((ROOT/'source_inventory.json').read_text(encoding='utf-8'))['电工电能新技术']['paragraphs']
secs={};sec=None
for r in inv:
    old=r['stream'];pid=r['pid']
    h=re.match(r'^(\d(?:\.\d)?)\s{2}',old)
    if h: sec=h[1];continue
    if pid=='P173':break
    if not sec or r['image'] or pid in CAPTIONS or re.match(r'^(?:(?:图|表)\d+\s{2}|Fig\.|Tab\.|注：)',old):continue
    s=TEXT.get(pid,old)
    s=re.sub(r'⟪M\d+⟫|【待作者[^】]*】','',s)
    secs[sec]=secs.get(sec,0)+len(re.findall('[\u4e00-\u9fff]',s))
for k,n in secs.items():
    if k in TARGETS: print(k,n,TARGETS[k],f'{(n/TARGETS[k]-1)*100:+.1f}%')
print('TOTAL',sum(secs.values()),'TARGET',sum(TARGETS.values()))
