"""Read-only discovery and transfer plan. File moves are performed by PowerShell."""
from pathlib import Path
from collections import Counter
import hashlib, json, re, subprocess, sys

sys.stdout.reconfigure(encoding='utf8')
PROJECT = Path('D:/Three motors journal')
PAPER = PROJECT / 'paper'
WORK = Path('C:/Users/xuan1/Documents/ChatGPT/三电机驱动')
BASE = PAPER / 'template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015'
TARGET = PAPER / 'template_format_20261013/电工电能新技术模板'
PLAN = WORK / 'ateee_transfer_plan_20261020.json'
skip = ['!**/figure_vendor/**','!**/__pycache__/**','!**/.git/**','!**/.venv/**','!**/node_modules/**']

def under(p, root):
    return p.is_relative_to(root)

def rg_files():
    args = ['rg','--files','--hidden']
    for s in skip: args += ['-g',s]
    args += [str(PROJECT), str(WORK)]
    raw = subprocess.run(args, capture_output=True, encoding='utf8', check=True).stdout
    return [Path(s) for s in raw.splitlines() if s]

def dest(p, shared=False):
    if under(p, BASE):
        rel = Path('历次修订') / p.relative_to(BASE)
    elif under(p, PROJECT):
        rel = Path('项目其他资料') / p.relative_to(PROJECT)
    elif under(p, WORK):
        rel = Path('工作区配套') / p.relative_to(WORK)
    else: raise ValueError(str(p))
    return TARGET / ('两刊共用资料副本' if shared else '') / rel

def content_hits():
    args = ['rg','-l','--hidden','--ignore-case','电工电能新技术|ateee']
    for s in skip: args += ['-g',s]
    for ext in ('md','txt','json','py','ps1','m','html','csv'):
        args += ['-g',f'*.{ext}']
    args += [str(PAPER), str(WORK)]
    r = subprocess.run(args, capture_output=True, encoding='utf8')
    assert r.returncode in (0,1), r.stderr
    return [Path(s) for s in r.stdout.splitlines() if s]

def main():
    files = rg_files()
    selected = {}
    keys = re.compile('电工电能新技术|ateee', re.I)
    def disallow(p):
        return (under(p,TARGET) or p.name.startswith(('ateee_relocation_candidates_', 'ateee_transfer_', 'organize_ateee_files_'))
                or p.name.startswith('~$'))
    for p in files:
        if disallow(p): continue
        if keys.search(str(p)):
            # Keep other journal's immutable packet self-contained.
            shared = any(x in ('drive','drive_old') for x in p.parts) and ('packets' in p.parts)
            selected[p] = ('copy' if shared else 'move', '期刊专属名称或目录' if not shared else '另一刊冻结包内共用规范')
    # All generic-named members in dedicated folders were selected by the path.
    # Shared notes and scripts remain available to the Drive branch.
    for p in content_hits():
        if disallow(p) or p in selected: continue
        if '.codex-remote-attachments' in p.parts:
            continue  # Attachment originals are preserved; actual guide is in packets.
        selected[p] = ('copy', '两刊共用的说明、脚本或记录')
    # Shared production assets from journal stages. Do not duplicate scientific result trees.
    for parent in {p.parent for p in selected if under(p,BASE) and p.suffix=='.docx'}:
        for name in ('figures','tools','既有PI整定记录_20261020'):
            folder = parent / name
            if folder.is_dir():
                for p in folder.rglob('*'):
                    if p.is_file() and not any(x in ('figure_vendor','__pycache__') for x in p.parts) and p not in selected:
                        if any(x.lower()=='drive' for x in p.parts): continue
                        selected[p] = ('copy', '制稿共用图件、工具或既有记录')
        for p in parent.glob('*.zip'):
            if p not in selected:
                selected[p] = ('copy', '两刊共同交付压缩包')
    entries = []
    for p,(action,reason) in sorted(selected.items(),key=lambda x:str(x[0]).casefold()):
        assert p.is_file() and not disallow(p)
        dst = dest(p, action=='copy')
        assert under(dst.resolve(), TARGET.resolve())
        assert not dst.exists(), 'Destination collision: '+str(dst)
        entries.append({'source':str(p.resolve()),'destination':str(dst.resolve()),'action':action,
                        'reason':reason,'bytes':p.stat().st_size,
                        'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    assert len({e['destination'].casefold() for e in entries})==len(entries)
    data = {'date':'2026-10-20','target':str(TARGET.resolve()),
            'allowed_source_roots':[str(PROJECT.resolve()),str(WORK.resolve())],
            'entries':entries}
    PLAN.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    print(json.dumps({'files':len(entries),'actions':dict(Counter(e['action'] for e in entries)),
                      'MB':round(sum(e['bytes'] for e in entries)/2**20,2),
                      'move_groups':dict(Counter(str(Path(e['source']).relative_to(BASE).parts[0]) if under(Path(e['source']),BASE) else '其他位置' for e in entries if e['action']=='move')),
                      'plan':str(PLAN)},ensure_ascii=False))

if __name__=='__main__': main()
