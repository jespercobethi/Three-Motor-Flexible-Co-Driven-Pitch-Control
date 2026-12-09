from compress_20261019_build import ROOT
import pdfplumber,json
for j in ('ateee','drive'):
    with pdfplumber.open(ROOT/f'qa_{j}/preview.pdf') as d:
        for i,p in enumerate(d.pages):
            words=[{'text':w['text'],'x':round(w['x0'],1),'y':round(w['top'],1)} for w in p.extract_words() if w['text'].startswith('0.062')]
            if words:print(j,i+1,words)
