"""Lossless Origin SVG overline cleanup & 600 DPI embedded-font export for Fig2-Fig4."""
from pathlib import Path
import json, re, hashlib, subprocess
from lxml import etree
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import toColor

ROOT = Path(__file__).resolve().parents[1]
PDFTOPPM = Path('C:/Program Files/WindowsApps/OpenAI.CodexPrimaryRuntime.v26-1123-915-0_26.1123.915.0_x64__3k8sg7r9htsxt/dependencies/native/poppler/Library/bin/pdftoppm.exe')
NS = {'s': 'http://www.w3.org/2000/svg'}
NUM = r'[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?'


def nums(s):
    return list(map(float, re.findall(NUM, s or '')))


def tag(e):
    return etree.QName(e).localname


def style(e):
    d = dict(e.attrib)
    for part in e.get('style', '').split(';'):
        if ':' in part:
            k, v = part.split(':', 1)
            d[k.strip()] = v.strip()
    return d


def points(s):
    v = nums(s)[0]
    return v * 72 if s.endswith('in') else v * 72 / 2.54 if s.endswith('cm') else v * 72 / 25.4 if s.endswith('mm') else v if s.endswith('pt') else v * 0.75


def path(c, d, p=None):
    tokens = re.findall('[A-Za-z]|' + NUM, d)
    p = c.beginPath() if p is None else p
    i = 0
    cmd = None
    x = y = 0.0
    start = (0.0, 0.0)
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
        op = cmd.upper()
        rel = cmd.islower()
        if op == 'Z':
            p.close()
            x, y = start
            cmd = None
            continue
        count = {'M': 2, 'L': 2, 'H': 1, 'V': 1, 'C': 6, 'Q': 4}.get(op)
        if count is None:
            raise ValueError('Unsupported SVG path: ' + str(cmd))
        v = list(map(float, tokens[i:i + count]))
        i += count
        if op in ['M', 'L']:
            xx, yy = v
            if rel:
                xx += x
                yy += y
            if op == 'M':
                p.moveTo(xx, yy)
                start = (xx, yy)
                cmd = 'l' if rel else 'L'
            else:
                p.lineTo(xx, yy)
            x, y = xx, yy
        elif op == 'H':
            x = v[0] + (x if rel else 0)
            p.lineTo(x, y)
        elif op == 'V':
            y = v[0] + (y if rel else 0)
            p.lineTo(x, y)
        elif op == 'C':
            if rel:
                v = [u + (x if j % 2 == 0 else y) for j, u in enumerate(v)]
            p.curveTo(*v)
            x, y = v[-2:]
        elif op == 'Q':
            if rel:
                v = [u + (x if j % 2 == 0 else y) for j, u in enumerate(v)]
            qx, qy, xx, yy = v
            p.curveTo(x + 2 * (qx - x) / 3, y + 2 * (qy - y) / 3, xx + 2 * (qx - xx) / 3, yy + 2 * (qy - yy) / 3, xx, yy)
            x, y = xx, yy
    return p


def render(root, target):
    for name, file in [('TNR', 'times.ttf'), ('TNRI', 'timesi.ttf'), ('TNRB', 'timesbd.ttf'), ('SimSun', 'simsun.ttc')]:
        pdfmetrics.registerFont(TTFont(name, 'C:/Windows/Fonts/' + file, subfontIndex=0))
    W, H = points(root.get('width')), points(root.get('height'))
    c = canvas.Canvas(str(target), pagesize=(W, H), pageCompression=1)
    c.setTitle('Origin scientific figure')
    c.setFillColorRGB(1, 1, 1)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    c.transform(1, 0, 0, -1, 0, H)
    masks = {e.get('id'): e for e in root.xpath('.//s:mask', namespaces=NS)}

    def visit(e, parent=None, top=False):
        kind = tag(e)
        s = {**(parent or {}), **style(e)}
        if kind in ['defs', 'mask', 'clipPath', 'desc', 'title'] or s.get('visibility') == 'hidden':
            return
        c.saveState()
        trans = e.get('transform')
        if trans:
            assert trans.startswith('matrix('), trans
            c.transform(*nums(trans))
        if kind == 'svg':
            vx, vy, vw, vh = nums(e.get('viewBox'))
            w = W if top else float(e.get('width'))
            h = H if top else float(e.get('height'))
            if not top:
                c.translate(float(e.get('x', '0')), float(e.get('y', '0')))
            c.scale(w / vw, h / vh)
            c.translate(-vx, -vy)
        if e.get('mask'):
            mask = masks[re.search('#([^)]*)', e.get('mask')).group(1)]
            rects = mask.xpath('.//s:rect[@fill="white"]', namespaces=NS)
            assert len(rects) == 1
            xywh = [float(rects[0].get(q)) for q in ['x', 'y', 'width', 'height']]
            p = c.beginPath()
            p.rect(*xywh)
            c.clipPath(p, stroke=0, fill=0)
            for hole in mask.xpath('.//s:path[@fill="black"]', namespaces=NS):
                p = c.beginPath()
                p.rect(*xywh)
                path(c, hole.get('d', ''), p)
                c.clipPath(p, stroke=0, fill=0, fillMode=0)
        stroke = s.get('stroke', 'none')
        fill = s.get('fill', 'black')
        if stroke != 'none':
            c.setStrokeColor(toColor(stroke))
            c.setLineWidth(float(s.get('stroke-width', '1')))
            c.setLineCap({'butt': 0, 'round': 1, 'square': 2}.get(s.get('stroke-linecap'), 0))
            c.setLineJoin({'miter': 0, 'round': 1, 'bevel': 2}.get(s.get('stroke-linejoin'), 0))
            dash = s.get('stroke-dasharray', 'none')
            c.setDash([] if dash == 'none' else nums(dash), float(s.get('stroke-dashoffset', 0)))
        if fill != 'none':
            c.setFillColor(toColor(fill))
        if kind in ['polyline', 'polygon']:
            a = nums(e.get('points'))
            p = c.beginPath()
            p.moveTo(a[0], a[1])
            for j in range(2, len(a), 2):
                p.lineTo(a[j], a[j + 1])
            if kind == 'polygon':
                p.close()
            c.drawPath(p, stroke=int(stroke != 'none'), fill=int(fill != 'none'))
        elif kind == 'path':
            c.drawPath(path(c, e.get('d', '')), stroke=int(stroke != 'none'), fill=int(fill != 'none'))
        elif kind == 'circle':
            c.circle(float(e.get('cx')), float(e.get('cy')), float(e.get('r')), stroke=int(stroke != 'none'), fill=int(fill != 'none'))
        elif kind == 'ellipse':
            x, y, rx, ry = [float(e.get(q)) for q in ['cx', 'cy', 'rx', 'ry']]
            c.ellipse(x - rx, y - ry, x + rx, y + ry, stroke=int(stroke != 'none'), fill=int(fill != 'none'))
        elif kind == 'rect':
            c.rect(*[float(e.get(q, '0')) for q in ['x', 'y', 'width', 'height']], stroke=int(stroke != 'none'), fill=int(fill != 'none'))
        elif kind == 'text':
            t = e.find('s:tspan', NS)
            assert t is not None and len(e) == 1
            value = t.text or ''
            xs = nums(t.get('x', e.get('x', '0')))
            ys = nums(t.get('y', e.get('y', '0')))
            family = s.get('font-family', '').split(',')[0].strip(" '\"")
            font = 'SimSun' if ('宋体' in family or family.startswith('SimSun')) else 'TNRI' if s.get('font-style') == 'italic' else 'TNRB' if s.get('font-weight', '400') in ['bold', '600', '700', '800', '900'] else 'TNR'
            size = float(s['font-size'])
            c.setFont(font, size)
            needs_fallback = font != 'SimSun' and any(ord(ch) >= 0x3000 for ch in value)
            if len(xs) == 1 and len(ys) == 1 and not needs_fallback:
                c.translate(xs[0], ys[0])
                c.scale(1, -1)
                c.drawString(0, 0, value)
            else:
                cursor = xs[0]
                for j, ch in enumerate(value):
                    xx = xs[j] if j < len(xs) else cursor
                    yy = ys[j] if j < len(ys) else ys[0]
                    charfont = 'SimSun' if font != 'SimSun' and ord(ch) >= 0x3000 else font
                    c.saveState()
                    c.translate(xx, yy)
                    c.scale(1, -1)
                    c.setFont(charfont, size)
                    c.drawString(0, 0, ch)
                    c.restoreState()
                    cursor = xx + pdfmetrics.stringWidth(ch, charfont, size)
        elif kind not in ['svg', 'g']:
            raise ValueError('Unsupported exact SVG primitive ' + kind)
        if kind in ['svg', 'g']:
            for child in e:
                visit(child, s)
        c.restoreState()

    visit(root, top=True)
    c.showPage()
    c.save()
    return W, H


def convert(source, out):
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    tree = etree.parse(str(source), parser)
    r = tree.getroot()
    original = etree.parse(str(source), parser).getroot()
    removed = []
    indices = []
    for i, p in enumerate(list(r.xpath('.//s:path', namespaces=NS))):
        prev = p.getprevious()
        d = p.get('d', '')
        v = nums(d)
        if (
            prev is not None and tag(prev) == 'text' and len(v) == 4
            and re.fullmatch('M\\s*' + NUM + '\\s*,\\s*' + NUM + '\\s*L\\s*' + NUM + '\\s*,\\s*' + NUM + '\\s*', d)
            and (v[0] == v[2] or v[1] == v[3])
        ):
            removed.append({'d': d, 'text': ''.join(prev.itertext()).strip()})
            indices.append(i)
            p.getparent().remove(p)
    expected = etree.parse(str(source), parser).getroot()
    ps = expected.xpath('.//s:path', namespaces=NS)
    for i in indices:
        ps[i].getparent().remove(ps[i])
    assert etree.tostring(expected, method='c14n') == etree.tostring(r, method='c14n')
    for q in ['text', 'polyline', 'polygon', 'circle', 'rect', 'mask']:
        assert [etree.tostring(e, method='c14n') for e in original.xpath('.//s:' + q, namespaces=NS)] == [
            etree.tostring(e, method='c14n') for e in r.xpath('.//s:' + q, namespaces=NS)
        ], q
    out.mkdir(exist_ok=True, parents=True)
    name = source.stem
    svg = out / (name + '.svg')
    svg.write_bytes(etree.tostring(tree, xml_declaration=True, encoding='UTF-8', pretty_print=True))
    size = render(r, out / (name + '.pdf'))
    p = subprocess.run([str(PDFTOPPM), '-r', '600', '-singlefile', '-png', str(out / (name + '.pdf')), str(out / name)], capture_output=True)
    assert p.returncode == 0, p.stderr
    with Image.open(out / (name + '.png')) as im:
        im.save(out / (name + '.png'), dpi=(600, 600))
        im.save(out / (name + '.tif'), dpi=(600, 600), compression='tiff_lzw')
        preview = im.copy()
        preview.thumbnail((1200, 1100))
        preview.save(out / (name + '_preview.png'))
    return {
        'figure': name,
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'corrected_svg_sha256': hashlib.sha256(svg.read_bytes()).hexdigest(),
        'removed_text_overlines': removed,
        'all_other_primitives_identical': True,
        'size_pt': size,
        'route': 'Native Origin SVG; isolated text-decoration correction; real font embedding; 600dpi raster exports',
    }


def main():
    source = ROOT / '工作记录' / 'native_exports'
    out = ROOT / '成图'
    result = [convert(p, out) for p in sorted(source.glob('Fig[234]_Origin.svg'))]
    (out / 'vector_verification.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps([
        {
            'figure': x['figure'],
            'removed_text_overlines': len(x['removed_text_overlines']),
            'all_other_primitives_identical': x['all_other_primitives_identical'],
        }
        for x in result
    ], ensure_ascii=False))


if __name__ == '__main__':
    main()
