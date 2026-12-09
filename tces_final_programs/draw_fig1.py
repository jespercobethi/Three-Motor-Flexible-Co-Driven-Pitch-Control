"""Rebuild Figure 1 as live-text SVG, vector PDF and a 600 dpi PNG."""
from __future__ import annotations
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from PIL import Image

SVG = 'http://www.w3.org/2000/svg'
ET.register_namespace('', SVG)
MM = 72 / 25.4
WIDTH, HEIGHT = 77 * MM, 147.0
NAME = '图1_三电机共驱变桨柔性传动结构'


def find_poppler():
    candidates = [os.environ.get('PDFTOPPM'), shutil.which('pdftoppm')]
    candidates += [str(Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')]
    for item in candidates:
        if item and Path(item).is_file():
            return item
    raise RuntimeError('Set PDFTOPPM to pdftoppm.exe, or add Poppler to PATH.')


def register_fonts():
    folder = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
    for name, filename in [('SimSun', 'simsun.ttc'), ('TNR', 'times.ttf'), ('TNR-I', 'timesi.ttf')]:
        pdfmetrics.registerFont(TTFont(name, str(folder / filename), subfontIndex=0))


def run(text, font='TNR', size=8, shift=0):
    return {'text': str(text), 'font': font, 'size': size, 'shift': shift}


def symbol(base, sub=None):
    value = [run(base, 'TNR-I')]
    if sub is not None:
        value.append(run(sub, 'TNR-I' if sub in ('β', 'i') else 'TNR', 6, 2.1))
    return value


class Scene:
    def __init__(self):
        self.items = []
        self.boxes = {}
        self.arrows = []

    def line(self, points, gid, arrow=False):
        self.items.append({'kind': 'polyline', 'points': points, 'id': gid, 'arrow': arrow})
        if arrow:
            self.arrows.append({'id': gid, 'points': points})

    def box(self, rect, gid):
        self.boxes[gid] = rect
        self.items.append({'kind': 'rect', 'rect': rect, 'id': gid})

    def text(self, x, y, parts, gid):
        if isinstance(parts, str):
            parts = [run(parts, 'SimSun')]
        self.items.append({'kind': 'text', 'x': x, 'y': y, 'parts': parts, 'id': gid})

    def export(self, out):
        out.mkdir(parents=True, exist_ok=True)
        root = ET.Element(f'{{{SVG}}}svg', width='77mm', height=f'{HEIGHT/MM:.8f}mm',
                          viewBox=f'0 0 {WIDTH} {HEIGHT}', version='1.1')
        ET.SubElement(root, 'title').text = NAME
        ET.SubElement(root, 'desc').text = 'Three elastic branches drive one blade. Main text 8 pt, scripts 6 pt; SimSun and Times New Roman.'
        defs = ET.SubElement(root, 'defs')
        marker = ET.SubElement(defs, 'marker', id='arrow', markerWidth='4.5', markerHeight='4.2',
                               refX='4.5', refY='2.1', orient='auto', markerUnits='userSpaceOnUse')
        ET.SubElement(marker, 'path', d='M0,0 L4.5,2.1 L0,4.2 Z', fill='black')
        ET.SubElement(root, 'rect', x='0', y='0', width=str(WIDTH), height=str(HEIGHT), fill='white')
        pdf = canvas.Canvas(str(out / (NAME + '.pdf')), pagesize=(WIDTH, HEIGHT), pageCompression=1, invariant=1)
        pdf.setTitle(NAME)
        pdf.setAuthor('')
        text_bounds = []
        for item in self.items:
            group = ET.SubElement(root, 'g', id=item['id'])
            pdf.setLineWidth(.75)
            pdf.setStrokeColorRGB(0, 0, 0)
            pdf.setFillColorRGB(1, 1, 1)
            if item['kind'] == 'rect':
                x, y, w, h = item['rect']
                ET.SubElement(group, 'rect', x=str(x), y=str(y), width=str(w), height=str(h),
                              stroke='black', fill='white', **{'stroke-width': '.75'})
                pdf.rect(x, HEIGHT - y - h, w, h, fill=1)
            elif item['kind'] == 'polyline':
                pts = item['points']
                attr = {'points': ' '.join(f'{x},{y}' for x, y in pts), 'stroke': 'black', 'fill': 'none', 'stroke-width': '.75'}
                if item['arrow']:
                    attr['marker-end'] = 'url(#arrow)'
                ET.SubElement(group, 'polyline', attr)
                p = pdf.beginPath()
                p.moveTo(pts[0][0], HEIGHT - pts[0][1])
                for x, y in pts[1:]:
                    p.lineTo(x, HEIGHT - y)
                pdf.drawPath(p)
                if item['arrow']:
                    (a, b), (x, y) = pts[-2:]
                    length = math.hypot(x-a, y-b)
                    ux, uy = (x-a)/length, (y-b)/length
                    p = pdf.beginPath()
                    p.moveTo(x, HEIGHT-y)
                    p.lineTo(x-4.5*ux-2.1*uy, HEIGHT-(y-4.5*uy+2.1*ux))
                    p.lineTo(x-4.5*ux+2.1*uy, HEIGHT-(y-4.5*uy-2.1*ux))
                    p.close()
                    pdf.setFillColorRGB(0, 0, 0)
                    pdf.drawPath(p, stroke=0, fill=1)
            else:
                parts, baseline = item['parts'], item['y']
                widths = [pdfmetrics.stringWidth(p['text'], p['font'], p['size']) for p in parts]
                cursor = item['x'] - sum(widths)/2
                t = ET.SubElement(group, 'text')
                bounds = []
                for p, w in zip(parts, widths):
                    font = p['font']
                    attrs = {'x': str(cursor), 'y': str(baseline+p['shift']),
                             'font-family': 'SimSun' if font == 'SimSun' else 'Times New Roman',
                             'font-size': str(p['size']), 'font-style': 'italic' if font == 'TNR-I' else 'normal', 'fill': 'black'}
                    ET.SubElement(t, 'tspan', attrs).text = p['text']
                    pdf.setFont(font, p['size'])
                    pdf.setFillColorRGB(0, 0, 0)
                    pdf.drawString(cursor, HEIGHT-baseline-p['shift'], p['text'])
                    asc, desc = pdfmetrics.getAscentDescent(font, p['size'])
                    bounds.append([cursor, baseline+p['shift']-asc, cursor+w, baseline+p['shift']-desc])
                    cursor += w
                text_bounds.append({'id': item['id'], 'text': ''.join(p['text'] for p in parts),
                                    'parts': parts, 'bounds': [min(b[0] for b in bounds), min(b[1] for b in bounds),
                                                               max(b[2] for b in bounds), max(b[3] for b in bounds)]})
        pdf.showPage()
        pdf.save()
        ET.ElementTree(root).write(out / (NAME+'.svg'), encoding='utf-8', xml_declaration=True)
        subprocess.run([find_poppler(), '-r', '600', '-png', '-singlefile', str(out / (NAME+'.pdf')), str(out / NAME)],
                       capture_output=True, check=True)
        with Image.open(out / (NAME+'.png')) as im:
            im.save(out / (NAME+'.png'), dpi=(600, 600))
            im.thumbnail((1500, 1500))
            im.save(out / (NAME+'_preview.png'))
        problems = []
        for t in text_bounds:
            a, b, c, d = t['bounds']
            if min(a, b) < 0 or c > WIDTH or d > HEIGHT:
                problems.append({'off_canvas': t['id']})
        for i, a in enumerate(text_bounds):
            for b in text_bounds[i+1:]:
                aa, bb = a['bounds'], b['bounds']
                if min(aa[2], bb[2])-max(aa[0], bb[0]) > .1 and min(aa[3], bb[3])-max(aa[1], bb[1]) > .1:
                    problems.append({'text_overlap': [a['id'], b['id']]})
        # The line segment test uses font ascent/descent, not just text anchors.
        for item in self.items:
            if item['kind'] != 'polyline':
                continue
            for start, stop in zip(item['points'], item['points'][1:]):
                for t in text_bounds:
                    l, top, r, bottom = t['bounds']
                    x1, y1 = start
                    x2, y2 = stop
                    cross = (y1 == y2 and top < y1 < bottom and min(max(x1,x2),r)-max(min(x1,x2),l) > .1)
                    cross |= (x1 == x2 and l < x1 < r and min(max(y1,y2),bottom)-max(min(y1,y2),top) > .1)
                    if cross:
                        problems.append({'line_text_intersection': [item['id'], t['id']]})
        report = {'status': 'PASS' if not problems else 'FAIL', 'size_mm': [77, HEIGHT/MM],
                  'line_width_pt': .75, 'main_text_pt': 8, 'scripts_pt': 6,
                  'nu_unicode': 'U+03BD', 'boxes': self.boxes, 'arrows': self.arrows,
                  'text_bounds': text_bounds, 'problems': problems,
                  'brief': 'Three separate elastic branches enter three distinct points of the same blade; opposing external load is defined in the caption.',
                  'authority': 'Author-supplied Figure 1 change list; no model or data changes.'}
        (out / '图1几何与字体核验.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
        assert not problems, problems
        return report


def draw(out):
    register_fonts()
    s = Scene()
    # The original three parallel rows and mechanical ordering are retained.
    for i, y in enumerate((24, 60, 96), 1):
        s.box((5, y-10, 35, 20), f'motor-{i}')
        s.text(22.5, y+2.6, [run('电机', 'SimSun'), run(i)], f'motor-label-{i}')
        s.text(22.5, y+20, symbol('θ', str(i))+[run(', ')]+symbol('ω', str(i)), f'motor-state-{i}')
        s.line([(40, y), (53, y)], f'motor-to-reducer-{i}')
        s.box((53, y-12, 35, 24), f'reducer-{i}')
        s.text(70.5, y-1, '减速器', f'reducer-label-{i}')
        s.text(70.5, y+9, symbol('N', str(i))+[run(':1')], f'reducer-ratio-{i}')
        s.line([(88, y), (98, y)], f'reducer-to-flexible-{i}')
        s.line([(98, y-8), (98, y+8)], f'parallel-in-{i}')
        points = [(98, y-8), (104, y-8)]
        points += [(107+j*3, y-8+(-2.8 if j%2 == 0 else 2.8)) for j in range(10)]
        points += [(137, y-8), (147, y-8)]
        s.line(points, f'spring-{i}')
        s.text(122, y-16, symbol('k', str(i)), f'stiffness-{i}')
        s.line([(98, y+8), (120, y+8)], f'damper-left-{i}')
        s.line([(120, y+4), (120, y+12)], f'damper-piston-{i}')
        s.line([(112, y+3), (134, y+3), (134, y+13), (112, y+13)], f'damper-cylinder-{i}')
        s.line([(134, y+8), (147, y+8)], f'damper-right-{i}')
        s.text(145, y+21, symbol('c', str(i)), f'damping-{i}')
        s.line([(147, y-8), (147, y+8)], f'parallel-out-{i}')
        s.line([(147, y), (178, y)], f'branch-torque-{i}', arrow=True)
        s.text(164, y-6, symbol('τ', str(i)), f'torque-label-{i}')
    s.box((178, 8, 36, 106), 'blade')
    s.text(196, 43, '叶片', 'blade-label')
    s.text(196, 65, symbol('β')+[run(', ')]+symbol('ν'), 'blade-motion')
    s.text(196, 87, symbol('J', 'β')+[run(', ')]+symbol('b', 'β'), 'blade-parameters')
    s.line([(196, 123), (196, 114)], 'external-load', arrow=True)
    s.text(196, 133, '外负载', 'external-load-label')
    s.text(196, 143, symbol('M', 'load')+[run('(')]+symbol('t')+[run(')')], 'external-load-symbol')
    r = s.export(out)
    assert len([a for a in r['arrows'] if a['id'].startswith('branch-torque')]) == 3
    print(json.dumps({'figure': str(out / (NAME+'.png')), 'status': r['status'], 'size_mm': r['size_mm']}, ensure_ascii=False))


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=Path(__file__).resolve().parent/'output/figure1')
    draw(ap.parse_args().out)
