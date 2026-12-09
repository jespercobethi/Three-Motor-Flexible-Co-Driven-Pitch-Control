from precise_round2_inventory import ROOT,BASE
from pathlib import Path
import urllib.request,hashlib,json,shutil
OUT=ROOT/'journal_sources';OUT.mkdir(exist_ok=True)
CACHE=BASE/'双期刊排版与独立审查_20261017/official_sources'
records=[]
for name,url,old in [('ateee_requirements.pdf','https://ateee.iee.ac.cn/CN/item/downloadFile.do?id=26','ateee_requirements.pdf'),('ateee_guide.doc','https://ateee.iee.ac.cn/CN/item/downloadFile.do?id=3','ateee_guide.doc'),('drive_guidance.html','https://www.au365.cn/magazine/tgzn/type/1.html','drive_guidance.html')]:
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':'https://ateee.iee.ac.cn/' if name.startswith('ateee') else 'https://www.au365.cn/'})
        with urllib.request.urlopen(req,timeout=20) as r:payload=r.read()
        fetched=True;error=None
    except Exception as e:
        payload=(CACHE/old).read_bytes();fetched=False;error=str(e)
    target=OUT/name;target.write_bytes(payload)
    same=(CACHE/old).exists() and hashlib.sha256(payload).digest()==hashlib.sha256((CACHE/old).read_bytes()).digest()
    records.append({'name':name,'url':url,'sha256':hashlib.sha256(payload).hexdigest(),'matches_verified_20261017_cache':same,'bytes':len(payload),'live_download_succeeded':fetched,'download_error':error,'fallback_date':None if fetched else '2026-10-17'})
    if name.startswith('ateee') and same:shutil.copy2(CACHE/(Path(name).stem+'.txt'),OUT/(Path(name).stem+'.txt'))
(OUT/'source_manifest.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(records,ensure_ascii=False))
