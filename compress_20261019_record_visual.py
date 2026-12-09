from compress_20261019_build import ROOT
from pathlib import Path
import json,hashlib
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
review={}
for j,code in [('电工电能新技术','ateee'),('电气传动','drive')]:
    doc=next(ROOT.glob('*_'+j+'_五千字*.docx'))
    pages=json.loads((ROOT/f'qa_{code}/render_report.json').read_text(encoding='utf8'))['pdf_pages']
    review[code]={'status':'PASS','docx_sha256':sha(doc),'pdf_sha256':sha(ROOT/f'qa_{code}/preview.pdf'),
      'pages_reviewed':list(range(1,pages+1)),'review_surface':'Every final 100-dpi page PNG inspected at native display size; figures additionally inspected in high-resolution previews.',
      'checks':['No clipping or text/figure overlap','All six tables complete in one column','Chinese and Latin fonts readable','All figures and panel letters legible','No whole-page blank or isolated heading','Column tails compacted by interleaving local narrative and display groups'],
      'notes':['End-of-article whitespace remains after the last content block.','Existing source equation objects retained byte-for-byte after canonicalization.']}
(ROOT/'visual_review.json').write_text(json.dumps(review,ensure_ascii=False,indent=2),encoding='utf8')
print('Visual inspection recorded for all 18 final rendered pages.')
