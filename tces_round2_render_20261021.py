from __future__ import annotations
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from pypdf import PdfReader
import pdfplumber
from PIL import Image, ImageDraw

ROOT=Path(r'D:/Three motors journal/paper/template_format_20261013/电工技术学报模板版/第二轮审阅意见精修_20261021')
POPPLER=Path(r'C:/Users/xuan1/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')


def main(qa):
    directory=ROOT/qa;pdf=directory/'preview.pdf'
    assert pdf.is_file()
    pages=directory/'pages';pages.mkdir(exist_ok=True)
    proc=subprocess.run([str(POPPLER),'-r','120','-png',str(pdf),str(pages/'page')],capture_output=True,text=True)
    (directory/'poppler.log').write_text(proc.stdout+'\n'+proc.stderr,encoding='utf-8')
    assert proc.returncode==0
    reader=PdfReader(str(pdf));images=sorted(pages.glob('page-*.png'))
    assert len(images)==len(reader.pages)
    summaries=[]
    with pdfplumber.open(pdf) as doc:
        for i,page in enumerate(doc.pages,1):
            text=page.extract_text(layout=False) or ''
            cols=[]
            for left,right in [(53,285),(291,545)]:
                boxes=[]
                for char in page.chars:
                    if char['x0']>=left-2 and char['x0']<right and 98<char['top']<795:
                        boxes.append((char['top'],char['bottom']))
                for image in page.images:
                    if image['x1']>left and image['x0']<right and image['bottom']>98 and image['top']<795:
                        boxes.append((max(98,image['top']),min(795,image['bottom'])))
                merged=[]
                for lo,hi in sorted(boxes):
                    if merged and lo<=merged[-1][1]+1:merged[-1][1]=max(merged[-1][1],hi)
                    else:merged.append([lo,hi])
                gaps=[(a[1],b[0],b[0]-a[1]) for a,b in zip(merged,merged[1:]) if b[0]-a[1]>45]
                cols.append({'x_range':[left,right],'first':merged[0][0] if merged else None,
                    'last':merged[-1][1] if merged else None,'internal_gaps_over_45pt':gaps})
            summaries.append({'page':i,'characters':len(text),'columns':cols,'images':len(page.images),
                              'text_preview':text[:110]})
    for start in range(0,len(images),6):
        selection=images[start:start+6];thumb_w=380;thumb_h=540
        sheet=Image.new('RGB',(thumb_w*3,thumb_h*2),'#e6e6e6');draw=ImageDraw.Draw(sheet)
        for j,p in enumerate(selection):
            im=Image.open(p).convert('RGB');im.thumbnail((thumb_w-16,thumb_h-28))
            x=(j%3)*thumb_w+(thumb_w-im.width)//2;y=(j//3)*thumb_h+20
            sheet.paste(im,(x,y));draw.text(((j%3)*thumb_w+10,(j//3)*thumb_h+3),f'Page {start+j+1}',fill='black')
        sheet.save(directory/f'contact-{start//6+1}.png')
    result={'renderer':'Microsoft Word 16.0 native PDF plus Poppler120dpi',
        'packaged_renderer_fallback_reason':'LibreOffice soffice.exe not found on PATH',
        'pdf_pages':len(reader.pages),'page_pngs':len(images),
        'pdf_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),'page_summaries':summaries}
    (directory/'render_report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    (directory/'page_text.txt').write_text('\n\n'.join(f'PAGE {i+1}\n'+(p.extract_text() or '') for i,p in enumerate(reader.pages)),encoding='utf-8')
    print(json.dumps({'pages':len(images),'qa':str(directory),
        'long_gaps':[{ 'page':p['page'],'columns':p['columns']} for p in summaries if any(c['internal_gaps_over_45pt'] for c in p['columns'])]},ensure_ascii=False,indent=2))


if __name__=='__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser();parser.add_argument('qa',default='qa01',nargs='?')
    main(parser.parse_args().qa)
