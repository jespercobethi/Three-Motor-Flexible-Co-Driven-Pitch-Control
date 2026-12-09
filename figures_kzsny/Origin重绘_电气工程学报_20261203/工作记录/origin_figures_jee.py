"""Editable Origin figures (Fig2-Fig4) for Tier-B major revision of 《可再生能源》.
Immutable precomputed tables only; full Origin Automation readback & verification.
"""
from pathlib import Path
import argparse, json, hashlib, re, sys, math
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(r'E:\ChatGPT\三电机驱动\figures_kzsny\Origin重绘_大修重投_20261202\data')
sys.path.insert(0, str(Path.home() / '.codex/editaplot/runtime/src'))
from origin_sciplot.origin_backend.execution_context import require_interactive_origin_context
from origin_sciplot.origin_backend.job_queue import origin_job_slot
from origin_sciplot.origin_backend.session import OriginSession
from origin_sciplot.origin_backend.export_utils import export_graph
from origin_sciplot.origin_backend.verify_utils import read_layer_geometry_percent, verify_plot_color

BLACK = '#000000'
DARK  = '#404040'
MID   = '#757575'
LIGHT = '#A0A0A0'
WIDTH = 156.0


def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf-8')


def table(name):
    return pd.read_csv(DATA / name, float_precision='round_trip')


def sheet(op, name, df):
    s = op.new_sheet('w', name)
    s.from_df(df, addindex=False)
    for c in df.select_dtypes(include=[np.number]):
        assert np.array_equal(
            np.asarray(s.to_list(c), dtype=float),
            df[c].to_numpy(dtype=float),
            equal_nan=True,
        ), (name, c)
    return s


def mixed(t):
    return ''.join(
        v if re.search('[\u4e00-\u9fff]', v) else r'\f:Times New Roman(' + v + ')'
        for v in re.findall('[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+', t)
    )


class Figure:
    def __init__(self, op, n, height, out):
        self.op, self.n, self.h, self.out = op, n, height, out
        self.g = op.new_graph('Fig' + str(n), template='Line')
        self.g.activate()
        assert op.lt_exec(
            f'page.nodark=1;page.updatetoprinter=0;page.kar=0;page.width=({WIDTH}/25.4)*page.resx;'
            f'page.height=({height}/25.4)*page.resy;doc -uw;'
        )
        self.g.set_int('background', op.ocolor('#FFFFFF'))
        self.pw = op.lt_float('page.width')
        self.ph = op.lt_float('page.height')
        self.fonts = {
            'cn': int(op.lt_float('font(宋体)')),
            'en': int(op.lt_float('font(Times New Roman)')),
        }
        assert all(v > 0 for v in self.fonts.values())
        self.layers = []
        self.texts = []
        self.series = []
        self.guides = []
        self.legends = []
        op.set_show(True)

    def text(self, lay, name, x, y, t, pt=8, west=False, rotate=0, align='center', color=BLACK):
        pt = round(pt * 2) / 2
        lay.activate()
        assert lay.obj.LT_execute(f'label -n {name} "X";')
        a = lay.label(name)
        assert a is not None
        a.text = t if west or '\\' in t else mixed(t)
        a.set_int('font', self.fonts['en' if west else 'cn'])
        a.set_float('fsize', pt)
        a.set_int('bold', 0)
        a.set_int('background', 0)
        a.set_int('color', self.op.ocolor(color))
        a.set_int('attach', 1)
        if rotate:
            a.set_float('rotate', rotate)
        self.op.lt_exec('doc -uw;')
        w = a.get_float('width')
        h = a.get_float('height')
        a.set_float('left', x / WIDTH * self.pw - (w / 2 if align == 'center' else w if align == 'right' else 0))
        a.set_float('top', y / self.h * self.ph - h / 2)
        self.texts.append((lay, name, a, t, pt))
        return a

    def layer(self, rect, xlim, ylim, xstep=1, ystep=1, xlog=False, ylog=False,
              xlabels=True, ylabels=True, xtitle='', ytitle='', ydec=0, xdec=0,
              box=False, tick_pt=8.0, tick_len=1.8, ytitle_dx=11.0, xtitle_dy=6.0):
        a = self.g[0] if not self.layers else self.g.add_layer(0)
        a.activate()
        for name in ['legend', 'xb', 'yl', 'xt', 'yr']:
            o = a.label(name)
            if o is not None:
                o.remove()
        left, top, width, height = rect
        a.set_int('unit', 1)
        a.set_int('fixed', 1)
        for prop, val in [
            ('left', left / WIDTH * 100),
            ('top', top / self.h * 100),
            ('width', width / WIDTH * 100),
            ('height', height / self.h * 100),
            ('factor', 1),
        ]:
            a.set_float(prop, val)
        a.axis('x').scale = 'log10' if xlog else 'linear'
        a.axis('y').scale = 'log10' if ylog else 'linear'
        a.xlim = (*xlim, xstep)
        a.ylim = (*ylim, ystep)
        for axis in ['x', 'y', 'x2', 'y2']:
            for prop, val in [('showGrids', 0), ('showAxes', 0), ('ticks', 0), ('minorTicks', 0)]:
                a.set_int(axis + '.' + prop, val)
            a.set_float(axis + '.thickness', 0.55)
            a.set_float(axis + '.tickthickness', 0.55)
            a.set_float(axis + '.ticklength', tick_len)
        for axis, show in [('x', xlabels), ('y', ylabels)]:
            a.set_int(axis + '.showAxes', 1 if axis == 'x' or ylabels else 0)
            a.set_int(axis + '.ticks', 1 if show else 0)
            for prop in ['showLabels', 'showlabel', 'label.show']:
                a.set_int(axis + '.' + prop, int(show))
            a.set_int(axis + '.label.font', self.fonts['en'])
            a.set_float(axis + '.label.pt', tick_pt)
            a.set_int(axis + '.label.type', 1)
            a.set_int(axis + '.label.numFormat', 1)
            a.set_int(axis + '.label.decPlaces', xdec if axis == 'x' else ydec)
        if box:
            a.set_int('x.showAxes', 3)
            a.set_int('y.showAxes', 3)
        if xlog:
            a.set_int('x.minorTicks', 8)
        if ylog:
            a.set_int('y.minorTicks', 8)
        record = {'object': a, 'rect': rect, 'xlim': xlim, 'ylim': ylim, 'xlog': xlog, 'ylog': ylog}
        self.layers.append(record)
        if xtitle:
            self.text(a, f'XTitle{len(self.layers)}', left + width / 2, top + height + xtitle_dy, xtitle, 8)
        if ytitle:
            self.text(a, f'YTitle{len(self.layers)}', left - ytitle_dx, top + height / 2, ytitle, 8, rotate=90)
        return a

    def xy(self, a, x, y):
        s = next(s for s in self.layers if s['object'] is a)
        l, t, w, h = s['rect']
        xmin, xmax = s['xlim']
        ymin, ymax = s['ylim']
        fx = (math.log10(x / xmin) / math.log10(xmax / xmin)) if s['xlog'] else (x - xmin) / (xmax - xmin)
        fy = (math.log10(y / ymin) / math.log10(ymax / ymin)) if s['ylog'] else (y - ymin) / (ymax - ymin)
        return l + w * fx, t + h * (1 - fy)

    def page_to_data(self, a, x, y):
        s = next(s for s in self.layers if s['object'] is a)
        l, t, w, h = s['rect']
        xmin, xmax = s['xlim']
        ymin, ymax = s['ylim']
        fx = (x - l) / w
        fy = 1 - (y - t) / h
        return (
            xmin * (xmax / xmin) ** fx if s['xlog'] else xmin + fx * (xmax - xmin),
            ymin * (ymax / ymin) ** fy if s['ylog'] else ymin + fy * (ymax - ymin),
        )

    def line(self, a, name, points, color=MID, width=0.55, dash=0, page=False):
        a.activate()
        if page:
            points = [self.page_to_data(a, x, y) for x, y in points]
        for i, (u, v) in enumerate(zip(points[:-1], points[1:])):
            tag = f'{name}_{i}'
            c = self.op.ocolor(color)
            assert a.obj.LT_execute(
                f'draw -n {tag} -c {c} -w {width} -d {dash} -l {{{u[0]},{u[1]},{v[0]},{v[1]}}};{tag}.color={c};'
            )
            self.guides.append({
                'layer': len(self.layers), 'name': tag,
                'data_coordinates': [u, v], 'color': color, 'dash': dash, 'width_pt': width,
            })

    def key(self, a, name, x, y, t, color=BLACK, dash=0, pt=7.5, seg_len=6.5):
        self.line(a, name, [(x, y), (x + seg_len, y)], color, 0.75, dash, page=True)
        self.text(a, name + 'Text', x + seg_len + 1.4, y, t, pt, align='left')

    def anchor_legend(self, layer, entries, *, corner='ur', split=None, pt=7.5, inset_x=1.5, inset_y=1.5):
        """Anchor linked, editable Origin legends inside a chosen corner of the plotting area."""
        pt = round(pt * 2) / 2
        layer.activate()
        panel_index = next(i for i, item in enumerate(self.layers) if item['object'] is layer)
        left, top, width, height = self.layers[panel_index]['rect']
        plot_indices = {plot.lt_range(): i for i, plot in enumerate(layer.plot_list(), 1)}
        labels = [(plot_indices[plot.lt_range()], label) for plot, label in entries]
        columns = [('Legend', labels)]
        if split is not None:
            columns = [('Legend', labels[split:]), ('LegendLeft', labels[:split])]
        right_mm = left + width - inset_x
        left_mm = left + inset_x
        for name, items in columns:
            legend = layer.label(name)
            if legend is None:
                command = 'legend;' if name == 'Legend' else f'label -n {name} "Legend";'
                assert layer.obj.LT_execute(command), name
                legend = layer.label(name)
            assert legend is not None, name
            legend_text = '\n'.join(
                rf'\l({index}) ' + (label if '\\' in label else mixed(label))
                for index, label in items
            )
            legend.set_int('link', 1)
            legend.text = legend_text
            legend.set_int('show', 1)
            legend.set_int('attach', 1)
            legend.set_int('font', self.fonts['cn'])
            legend.set_float('fsize', pt)
            legend.set_int('bold', 0)
            legend.set_int('background', 0)
            legend.set_int('showframe', 0)
            assert self.op.lt_exec('doc -uw;')
            for _ in range(2):
                w = legend.get_float('width')
                h = legend.get_float('height')
                assert w > 0 and h > 0, (self.n, panel_index, name, w, h)
                if corner in ('ur', 'lr'):
                    legend.set_float('left', right_mm / WIDTH * self.pw - w)
                else:
                    legend.set_float('left', left_mm / WIDTH * self.pw)
                if corner in ('ur', 'ul'):
                    legend.set_float('top', (top + inset_y) / self.h * self.ph)
                else:
                    legend.set_float('top', (top + height - inset_y) / self.h * self.ph - h)
                assert self.op.lt_exec('doc -uw;')
            # Final strict interior clamp using actual readback box
            w = legend.get_float('width')
            h = legend.get_float('height')
            if corner in ('lr', 'll'):
                y_cur = legend.get_float('top')
                y_max = (top + height - inset_y) / self.h * self.ph - h
                if y_cur > y_max:
                    legend.set_float('top', y_max)
                    assert self.op.lt_exec('doc -uw;')
            if corner in ('ur', 'lr'):
                right_mm -= (w / self.pw * WIDTH) + 1.2
            else:
                left_mm += (w / self.pw * WIDTH) + 1.2
            self.texts.append((layer, name, legend, legend_text, pt))
            self.legends.append((panel_index, legend, name, [label for _, label in items]))

    def plot(self, a, s, y, x, color=BLACK, dash=0, width=0.75, kind='l', symbol=2, size=3.5, filled=False, role='source'):
        a.activate()
        p = a.add_plot(s, y, x, type=kind)
        assert p is not None
        p.color = color
        p.set_cmd(f'-w {round(width * 500)}')
        if kind != 'c':
            p.set_cmd(f'-d {dash}')
        if kind in ['s', 'y']:
            p.symbol_kind = symbol
            p.symbol_size = size
            p.symbol_interior = 0 if filled else 2
        p.set_cmd(f'-c color({color})')
        arr = np.asarray(s.to_list(y), dtype='<f8')
        self.series.append({
            'layer_index': self.layers.index(next(v for v in self.layers if v['object'] is a)),
            'workbook': s.get_book().lname or s.get_book().name,
            'worksheet': s.name,
            'x': x, 'y': y, 'rows': len(arr),
            'sha256': hashlib.sha256(arr.tobytes()).hexdigest(),
            'color': color, 'dash': dash, 'kind': kind, 'role': role, 'object': p,
        })
        return p

    def caption(self, a, letter, t, y, x=None, pt=8.0):
        s = next(s for s in self.layers if s['object'] is a)
        left, _, width, _ = s['rect']
        self.text(a, 'Panel' + letter, x if x is not None else left + width / 2, y, f'({letter}) {t}', pt)

    def shade(self, a, start=2.70, end=3.25, color='#EFEFEF', role='display-only shaded band'):
        s = next(s for s in self.layers if s['object'] is a)
        lo, hi = s['ylim']
        data = sheet(self.op, f'Band{self.n}_{len(self.layers)}', pd.DataFrame({'X': [start, end], 'High': [hi, hi], 'Low': [lo, lo]}))
        high = self.plot(a, data, 'High', 'X', color, width=0.02, role=role)
        self.plot(a, data, 'Low', 'X', color, width=0.02, role=role)
        high.set_fill_area(above=self.op.ocolor(color), type=9, below=self.op.ocolor(color))

    def export(self):
        self.g.activate()
        self.op.lt_exec('doc -uw;')
        state = {
            'figure': self.n, 'width_mm': WIDTH, 'height_mm': self.h, 'graph_name': self.g.name,
            'native_page_inches': [
                self.op.lt_float('page.width/page.resx'),
                self.op.lt_float('page.height/page.resy'),
            ],
            'layers': [], 'texts': [], 'series': [], 'guides': self.guides, 'legends': [], 'raster_imports': False,
        }
        assert abs(state['native_page_inches'][0] * 25.4 - WIDTH) < 0.3
        for rec in self.layers:
            a = rec['object']
            geo = read_layer_geometry_percent(self.op, a)
            axes = {
                q + '.' + p: float(a.get_float(q + '.' + p))
                for q in ['x', 'y']
                for p in ['from', 'to', 'type', 'label.pt', 'label.font', 'ticks', 'showAxes', 'showLabels', 'label.type']
            }
            if a.get_int('y.IndivScale') == 1:
                axes.update({
                    'y2.' + p: float(a.get_float('y2.' + p))
                    for p in ['from', 'to', 'type', 'label.pt', 'label.font', 'ticks']
                })
            state['layers'].append({'rect_mm': rec['rect'], 'geometry': geo, 'axes': axes})
        for a, name, obj, t, pt in self.texts:
            a.activate()
            info = {k: float(obj.get_float(k)) for k in ['font', 'fsize', 'attach', 'left', 'top', 'width', 'height', 'rotate']}
            assert abs(info['fsize'] - pt) < 0.05, (name, info['fsize'], pt)
            state['texts'].append({'name': name, 'text': t, **info})
        for index, legend, name, entries in self.legends:
            left, top, width, height = self.layers[index]['rect']
            x = legend.get_float('left') / self.pw * WIDTH
            y = legend.get_float('top') / self.ph * self.h
            w = legend.get_float('width') / self.pw * WIDTH
            h = legend.get_float('height') / self.ph * self.h
            assert left < x and top < y and x + w < left + width and y + h < top + height, (
                self.n, index, name, x, y, w, h, left, top, width, height
            )
            state['legends'].append({'panel': chr(97 + index), 'name': name, 'entries': entries, 'rect_mm': [x, y, w, h]})
        for i, s in enumerate(self.series):
            p = s['object']
            ss = {k: v for k, v in s.items() if k != 'object'}
            ss['color_readback'] = verify_plot_color(self.op, p, s['color'], variable_name=f'__c_{self.n}_{i}')
            state['series'].append(ss)
        self.out.mkdir(parents=True, exist_ok=True)
        name = f'Fig{self.n}_Origin'
        export_graph(
            self.op, self.g,
            self.out / (name + '.png'),
            self.out / (name + '.pdf'),
            self.out / (name + '.tif'),
            raster_width=3685,
        )
        assert self.g.save_fig(str(self.out / (name + '.svg')), type='svg')
        dump(self.out / (name + '_readback.json'), state)
        return state


def fig2(op, out):
    """Fig 2: Frequency mismatch (with b±30%), FINAL (15 ms, 120) N=200 decomposition (+SD & divider), & stability boundary."""
    f = Figure(op, 2, 122.0, out)

    # Panel (a): Frequency response mismatch
    raw = table('branch_frequency_response.csv')
    s = sheet(op, 'Frequency', raw)
    a = f.layer(
        [16, 4, 132, 39], (2, 200), (0, 4.85), xlog=True, xstep=1, ystep=1,
        xtitle=r'角频率 \f:Times New Roman(\i(ω) / (rad/s))',
        ytitle=r'幅值增益 \f:Times New Roman(|\i(G)(j\i(ω))|)',
    )
    specs = [
        ('G_nom_mag',      r'名义支路 \f:Times New Roman(|\i(G)\-(n)(j\i(ω))|)', BLACK, 0),
        ('G_stiff_mag',    r'刚-轻支路 \f:Times New Roman((\i(k)+25%, \i(J)−20%, \i(c)+20%, \i(b)−30%))', DARK, 1),
        ('G_soft_mag',     r'柔-重支路 \f:Times New Roman((\i(k)−25%, \i(J)+20%, \i(c)−20%, \i(b)+30%))', MID, 2),
        ('G_mismatch_mag', r'频率响应差模分量 \f:Times New Roman(|\i(G)\-(stiff)−\i(G)\-(soft)|)', BLACK, 3),
    ]
    freq_plots = []
    for i, (field, label, c, d) in enumerate(specs):
        p = f.plot(a, s, field, 'w_rad_s', c, d, 0.95 if i in [0, 3] else 0.78)
        freq_plots.append((p, label))
    for w, d in [(24, 2), (30.43, 1)]:
        f.line(a, 'W' + str(int(w)), [(w, 0), (w, 4.85)], MID, 0.5, d)
    wx1, _ = f.xy(a, 22.8, 4.55)
    wx2, _ = f.xy(a, 31.8, 4.55)
    f.text(a, 'Wc', wx1, 6.8, r'\i(ω)\-(c)=24 rad/s', 7.5, west=True, align='right')
    f.text(a, 'Wd', wx2, 6.8, r'\i(ω)\-(d)=30.43 rad/s', 7.5, west=True, align='left')
    pk = sheet(op, 'Peak', pd.DataFrame({'X': [25.162], 'Y': [3.841]}))
    f.plot(a, pk, 'Y', 'X', kind='s', size=3.8)
    f.anchor_legend(a, freq_plots, corner='ul', pt=6.5, inset_x=1.6, inset_y=1.0)
    f.line(a, 'PeakPtr', [(26.2, 3.841), (36.0, 3.841)], MID, 0.5, 0)
    px_lbl, py_lbl = f.xy(a, 37.5, 3.841)
    f.text(a, 'PeakLabel', px_lbl, py_lbl, '差模峰值 3.841 (25.16 rad/s)', 7.2, align='left')
    f.caption(a, 'a', '参数摄动下柔性支路频域响应与频率响应差模分量', 54.5, x=82, pt=8.0)

    # Panel (b): FINAL (15 ms, lam=120) N=200 Oblique-Projection & 15 ms Prediction (+SD bars & divider)
    dec_raw = table('final_v2_n200_error_decomposition.csv')
    sheet(op, 'FinalDecompRaw', dec_raw)
    dec_sum = table('final_v2_n200_error_decomposition_summary.csv')
    bars = sheet(op, 'FinalDecompSummary', dec_sum)
    b = f.layer(
        [16, 65, 58, 34], (0.35, 5.95), (0, 1750), xlabels=False, xstep=1, ystep=500,
        ytitle='误差 RMS / (N·m)',
    )
    f.plot(b, bars, 'mean_Nm', 'bar_x', MID, kind='c', width=0.52)
    f.line(b, 'GroupDiv', [(3.65, 0), (3.65, 1680)], DARK, 0.55, 1)
    gx1, gy_hdr = f.xy(b, 2.0, 1620)
    gx2, _ = f.xy(b, 4.8, 1620)
    f.text(b, 'Grp1', gx1, gy_hdr, '当拍重构分解', 7.0)
    f.text(b, 'Grp2', gx2, gy_hdr, '15 ms差模预测', 7.0)
    names = ['总重构', '沿ρ\n分量', '差模项', '15 ms\n保持', '15 ms\n预测']
    for i, row in dec_sum.iterrows():
        bx = float(row['bar_x'])
        mu = float(row['mean_Nm'])
        sd = float(row['sd_Nm'])
        # Upper +SD whisker & cap in data coords
        f.line(b, f'ErrStem{i}', [(bx, mu), (bx, mu + sd)], BLACK, 0.6, 0)
        f.line(b, f'ErrCap{i}', [(bx - 0.14, mu + sd), (bx + 0.14, mu + sd)], BLACK, 0.6, 0)
        xx, yy = f.xy(b, bx, mu + sd)
        f.text(b, f'BarVal{i}', xx, yy - 2.3, f'{mu:.0f}', 7.3, west=True)
        for k, line in enumerate(names[i].split('\n')):
            f.text(b, f'Cat{i}_{k}', xx, 102.2 + k * 3.1, line, 7.2)
    f.caption(b, 'b', '终选斜投影分解与15 ms预测（N=200，均值+SD）', 115.5, x=45, pt=7.6)

    # Panel (c): Validation performance & worst-corner fast-mode stability boundary
    c = f.layer(
        [94, 65, 58, 34], (8, 31), (518, 718), xstep=5, ystep=50,
        xtitle=r'预测时域 \f:Times New Roman(\i(T)\-(p) / ms)',
        ytitle='验证集比例偏差 RMS / (N·m)',
    )
    f.shade(c, start=8.0, end=13.5, color='#EFEFEF', role='display-only worst-corner instability band')
    f.line(c, 'LocalLimit', [(13.5, 518), (13.5, 718)], DARK, 0.55, 2)
    lam_plots = []
    for i, lam in enumerate([60, 90, 120, 160]):
        data = table(f'grid_v2_lam{lam:03d}.csv')
        sheet(op, 'GridSource' + str(lam), data)
        ok = data.loc[data['va_fail'] == 0, ['Tp_ms', 'va_share']]
        w = sheet(op, 'FeasibleGrid' + str(lam), ok)
        p = f.plot(c, w, 'va_share', 'Tp_ms', [BLACK, DARK, BLACK, MID][i], i, width=0.75, kind='y', symbol=[2, 1, 3, 5][i], size=3.2)
        lam_plots.append((p, rf'\f:Times New Roman(\i(λ)={lam} rad/s)'))
    selected = table('grid_v2_lam120.csv').loc[lambda t: t['Tp_ms'] == 15, 'va_share'].iloc[0]
    pt_sel = sheet(op, 'Selected', pd.DataFrame({'X': [15.0], 'Y': [selected]}))
    f.plot(c, pt_sel, 'Y', 'X', kind='s', symbol=3, size=5.2, filled=True, role='selected frozen point')
    f.anchor_legend(c, lam_plots, corner='lr', pt=6.5, inset_x=1.2, inset_y=1.2)
    f.line(c, 'SelPtr', [(15.0, selected - 4.0), (17.5, 539.0)], BLACK, 0.5, 0)
    sx, sy = f.xy(c, 19.2, 531.0)
    f.text(c, 'Chosen', sx, sy, '选定点：15 ms, λ=120', 6.8, align='center')
    lx, ly1 = f.xy(c, 14.0, 700.0)
    _, ly2 = f.xy(c, 14.0, 680.0)
    f.text(c, 'LocalText1', lx, ly1, r'最劣角点 \f:Times New Roman(\i(T)\-(p)≤13 ms)失稳(\f:Times New Roman(\i(λ)=120))', 6.6, align='left')
    f.text(c, 'LocalText2', lx, ly2, r'1 ms延迟 \f:Times New Roman(\i(T)\-(p)=18 ms)角点局部稳定', 6.6, align='left')
    f.caption(c, 'c', '验证集（N=8）无越限性能与快模态局部稳定边界', 115.5, x=123, pt=7.6)
    return f.export()


def fig3(op, out):
    """Fig 3: N=200 10-method scatter (explicit log y-scale) + 4x50 stratified 95% CIs."""
    f = Figure(op, 3, 86.0, out)
    df = table('summary_10methods_fresh_N200.csv')
    sheet(op, 'SummaryRaw', df)
    a = f.layer(
        [15, 3, 61, 66], (0.048, 0.218), (500, 7500), xstep=0.05, xdec=2, ylog=True, ystep=1,
        xtitle='桨距角跟踪 RMSE / (°)',
        ytitle='比例偏差 RMS / (N·m)（对数坐标）',
    )
    a.set_int('y.showLabels', 0)
    a.set_int('y.showlabel', 0)
    a.set_int('y.label.show', 0)
    a.set_int('y.ticks', 0)
    a.set_int('y.minorTicks', 0)
    for v in [500, 700, 1000, 1500, 2000, 3000, 4000, 6000]:
        _, yy = f.xy(a, 0.048, v)
        f.text(a, 'YTick' + str(v), 13.5, yy, str(v), 8, west=True, align='right')
        f.line(a, 'YMark' + str(v), [(15, yy), (16.5, yy)], BLACK, 0.55, page=True)

    tx = [0.142, 0.112, 0.130, 0.082, 0.082, 0.082, 0.082, 0.082, 0.082, 0.081]
    ty = [790, 3250, 2380, 1700, 1410, 1150, 970, 695, 840, 575]
    names = [
        '主从PI', '偏差耦合[6]', '转矩均衡PI', '静态WLS[9]', '文献[7]适配法',
        '文献[10]适配法', '文献[11]适配法', '文献[12]适配法', '含等速惩罚法', '动态预测分配法',
    ]
    methods = []
    for i, row in df.iterrows():
        q = sheet(op, 'Method' + str(i + 1), pd.DataFrame({'X': [row.angle_rmse_mean_deg], 'Y': [row.share_rms_mean_Nm]}))
        marker = f.plot(a, q, 'Y', 'X', kind='s', size=4.6 if i == 9 else 3.6, symbol=3 if i == 9 else 2, filled=(i == 9))
        methods.append((marker, f'M{i + 1} {names[i]}'))
        px, py = f.xy(a, row.angle_rmse_mean_deg, row.share_rms_mean_Nm)
        lx, ly = f.xy(a, tx[i], ty[i])
        if i != 0:
            f.line(a, 'Leader' + str(i), [(px, py), (lx - 1.2, ly)], LIGHT, 0.45, page=True)
        f.text(a, 'MethodLabel' + str(i), lx, ly, f'M{i + 1} ({row.share_rms_mean_Nm:.0f})', 7.4, west=True, align='left')
    f.anchor_legend(a, methods, corner='ur', split=5, pt=6.6, inset_x=1.2, inset_y=1.2)
    f.caption(a, 'a', '10种方法跟踪与协调对比（N=200）', 82.0, x=45.5, pt=8.0)

    # Panel (b): 4x50 Stratified Bootstrap 95% CIs
    strat = table('stratified_n200_stats.csv')
    sheet(op, 'StratifiedRaw', strat)
    b = f.layer(
        [115, 3, 38, 66], (-670, 45), (0.4, 8.6), xstep=200, ystep=1,
        xtitle='配对差 / (N·m)（负值为本文更优）',
    )
    ids = [
        'static_capacity_ladrc', 'he2024_adrc_cc', 'jing2023_dca',
        'ma2025_hkelm', 'master_torque_pi', 'dynamic_v1_orig', 'kahsay2026_ido',
    ]
    labels = ['静态WLS[9]', '文献[7]适配法', '文献[10]适配法', '文献[11]适配法', '主从PI', '含等速惩罚法', '文献[12]适配法']
    forest_axis = sheet(op, 'ComparatorAxis', pd.DataFrame({'Row': range(1, 8), 'Comparator': labels[::-1]}))
    forest_range = f'{forest_axis.lt_range(False)}!col({forest_axis.lt_col_index("Comparator")})'
    forest_legend = None
    for i, (key, label) in enumerate(zip(ids, labels)):
        row = strat.loc[strat['method'] == key].iloc[0]
        y = 7 - i
        lo, hi, md = float(row['strat_ci_lo']), float(row['strat_ci_hi']), float(row['diff'])
        q = sheet(op, 'Interval' + str(i), pd.DataFrame({'X': [lo, hi], 'Y': [y, y]}))
        m = sheet(op, 'Mean' + str(i), pd.DataFrame({'X': [md], 'Y': [y]}))
        interval = f.plot(b, q, 'Y', 'X', width=0.85)
        mean = f.plot(b, m, 'Y', 'X', kind='s', size=3.4)
        if i == 0:
            forest_legend = [(mean, '配对平均差'), (interval, '分层95%置信区间')]
        for j, v in enumerate([lo, hi]):
            f.line(b, f'Cap{i}_{j}', [(v, y - 0.13), (v, y + 0.13)], BLACK, 0.75)
        _, yp = f.xy(b, md, y)
        val_txt = f'−{abs(md):.1f}'
        if i in (4, 5, 6):
            xp, _ = f.xy(b, lo, y)
            f.text(b, 'Diff' + str(i), xp - 1.6, yp, val_txt, 7.4, west=True, align='right')
        else:
            xp, _ = f.xy(b, hi, y)
            f.text(b, 'Diff' + str(i), xp + 1.4, yp, val_txt, 7.4, west=True, align='left')
    b.activate()
    assert b.obj.LT_execute(f'range forest_category={forest_range};axis -ps Y T forest_category;layer.y.TicksByData$="1 2 3 4 5 6 7";')
    b.set_int('y.showAxes', 1)
    b.set_int('y.showLabels', 1)
    b.set_int('y.ticks', 1)
    b.set_int('y.label.font', f.fonts['cn'])
    b.set_float('y.label.pt', 7.8)
    assert b.get_int('y.label.type') == 2
    f.text(b, 'ComparatorTitle', 86, 36, '对照方法', 8, rotate=90)
    f.line(b, 'Zero', [(0, 0.4), (0, 7.45)], MID, 0.55, 1)
    f.anchor_legend(b, forest_legend, corner='ur', pt=7.0, inset_x=1.2, inset_y=1.2)
    f.caption(b, 'b', '7项主对照分层95%CI（本文减对照）', 82.0, x=124, pt=7.5)
    return f.export()


def fig4(op, out):
    """Fig 4: HeavyLoad+Derating Time-Domain Comparison with 2 s zoom inset & unified kN*m."""
    f = Figure(op, 4, 125.0, out)
    states = table('heavyload_states_all_points.csv')
    control = table('heavyload_control_all_points.csv')
    sheet(op, 'HeavyStatesRaw', states)
    sheet(op, 'HeavyControlRaw', control)

    plot_df = states.copy()
    for c in plot_df.columns:
        if c.endswith('_Nm'):
            plot_df[c] = plot_df[c] / 1000.0
    ctl = control.copy()
    for c in ['Request_Nm', 'Feasible_Nm']:
        ctl[c] = ctl[c] / 1000.0
    ss = sheet(op, 'HeavyStatePlot', plot_df)
    cc = sheet(op, 'HeavyControlPlot', ctl)

    # Panel (a): Pitch angle tracking (legend in lower-right open space -> higher vertical resolution!)
    a = f.layer(
        [15, 3, 53, 46], (0, 6), (-0.1, 3.55), xstep=1, ystep=1, ydec=0,
        xtitle=r'时间 \f:Times New Roman(\i(t) / s)',
        ytitle=r'桨距角 \f:Times New Roman(\i(β) / (°))',
    )
    f.shade(a)
    reference = f.plot(a, ss, 'Reference_deg', 'Time', MID, 2, 0.78)
    governed  = f.plot(a, cc, 'Governed_deg',  'Time', DARK, 3, 0.78)
    master    = f.plot(a, ss, 'Master_deg',    'Time', DARK, 1, 0.78)
    dynamic   = f.plot(a, ss, 'Dynamic_deg',   'Time', BLACK, 0, 0.95)
    f.anchor_legend(
        a,
        [
            (reference, r'原始参考 \f:Times New Roman(\i(β)\-(ref))'),
            (governed,  r'折减参考 \f:Times New Roman(\i(β)\-(g))'),
            (master,    '主从PI'),
            (dynamic,   '动态预测分配法'),
        ],
        corner='lr', pt=6.8, inset_x=1.4, inset_y=1.4,
    )
    lx, ly = f.xy(a, 2.975, 3.22)
    f.text(a, 'LoadText', lx, ly, '180 kN·m重载', 7.2)
    f.caption(a, 'a', '典型重载算例桨距角跟踪响应', 60.5, x=41.5, pt=8.0)

    # Panel (b): Branch shaft torques + target proportions (fixed 轴转矩 & dummy index m + clean 2 s zoom inset!)
    b = f.layer(
        [94, 3, 53, 46], (0, 6), (-15, 110), xstep=1, ystep=20,
        xtitle=r'时间 \f:Times New Roman(\i(t) / s)',
        ytitle=r'叶片侧支路轴转矩 \f:Times New Roman(\i(τ)\-(i) / (kN·m))',
    )
    f.shade(b)
    specs = [
        ('Tau1_Nm',    BLACK, 0, 0.85),
        ('Tau2_Nm',    DARK,  1, 0.80),
        ('Tau3_Nm',    BLACK, 3, 0.85),
        ('Target1_Nm', MID,   2, 0.75),
        ('Target3_Nm', BLACK, 2, 0.80),
    ]
    torque_plots = [f.plot(b, ss, col, 'Time', c, d, w) for col, c, d, w in specs]
    keys = [
        r'\f:Times New Roman(\i(τ)\-(1)) 实际',
        r'\f:Times New Roman(\i(τ)\-(2)) 实际',
        r'\f:Times New Roman(\i(τ)\-(3)) 实际',
        r'\f:Times New Roman(\i(ρ)\-(1,2)Σ\i(τ)\-(m))',
        r'\f:Times New Roman(\i(ρ)\-(3)Σ\i(τ)\-(m))',
    ]
    f.anchor_legend(b, list(zip(torque_plots, keys)), corner='ul', pt=6.4, inset_x=1.2, inset_y=1.0)
    f.line(b, 'Derating', [(2.0, -15), (2.0, 110)], MID, 0.5, 2)
    dx, dy = f.xy(b, 2.08, -6.0)
    f.text(b, 'DeratingText', dx, dy, '2 s降额', 6.8, align='left')
    f.caption(b, 'b', '实际支路轴转矩与目标比例', 60.5, x=120.5, pt=8.0)

    # Panel (b) native Origin zoom inset on [1.96, 2.18] s in top-right open area (t=3.6..5.9, y=50..104)
    zmask = (plot_df['Time'] >= 1.96) & (plot_df['Time'] <= 2.18)
    zdf = plot_df.loc[zmask, ['Time', 'Tau1_Nm', 'Tau2_Nm', 'Tau3_Nm', 'Target1_Nm', 'Target3_Nm']].reset_index(drop=True)
    zs = sheet(op, 'HeavyZoom2s', zdf)
    b_in = f.layer(
        [128.0, 7.5, 18.0, 16.5], (1.96, 2.18), (16, 44),
        xstep=0.1, ystep=10, xdec=1, ydec=0,
        box=True, tick_pt=6.0, tick_len=1.0,
    )
    for col, c, d, w in specs:
        f.plot(b_in, zs, col, 'Time', c, d, w * 0.85, role='zoom inset 2 s derating')
    f.text(b_in, 'ZoomTitle', 137.0, 5.5, '2 s降额放大', 6.5)

    # Panel (c): Instantaneous proportion deviation (fixed y-label & unified kN*m & updated citations!)
    c = f.layer(
        [15, 67, 53, 46], (0, 6), (0, 9.8), xstep=1, ystep=2,
        xtitle=r'时间 \f:Times New Roman(\i(t) / s)',
        ytitle=r'瞬时比例偏差 \f:Times New Roman(\i(e)\-(share,k) / (kN·m))',
    )
    f.shade(c)
    spec_c = [
        ('Share_2_Nm', '静态WLS[9] (RMS 1.26 kN·m)', DARK, 2, 0.75),
        ('Share_3_Nm', '文献[11]适配法 (RMS 0.94 kN·m)', MID, 1, 0.75),
        ('Share_4_Nm', '文献[12]适配法 (RMS 0.87 kN·m)', DARK, 3, 0.75),
        ('Share_5_Nm', '动态预测分配法 (RMS 0.69 kN·m)', BLACK, 0, 0.92),
    ]
    share_legend = [(f.plot(c, ss, field, 'Time', col, dash, width), label) for field, label, col, dash, width in spec_c]
    f.anchor_legend(c, share_legend, corner='ur', pt=6.6, inset_x=1.2, inset_y=1.2)
    f.caption(c, 'c', '叶片侧瞬时转矩比例偏差对比', 123.0, x=41.5, pt=8.0)

    # Panel (d): Total torque command & authority factor
    d = f.layer(
        [94, 67, 53, 46], (0, 6), (-10, 500), xstep=1, ystep=100,
        xtitle=r'时间 \f:Times New Roman(\i(t) / s)',
        ytitle='总转矩指令 / (kN·m)',
    )
    f.shade(d)
    request   = f.plot(d, cc, 'Request_Nm',  'Time', DARK,  1, 0.78)
    feasible  = f.plot(d, cc, 'Feasible_Nm', 'Time', BLACK, 0, 0.92)
    authority = f.plot(d, cc, 'Authority',   'Time', BLACK, 3, 0.82)
    authority.set_cmd('-ay 2')
    d.set_int('y.IndivScale', 1)
    d.axis('y2').set_limits(0, 1.4, 0.2)
    d.set_int('y2.ticks', 1)
    d.set_int('y2.minorTicks', 0)
    for prop in ['showlabel', 'label.show']:
        d.set_int('y2.' + prop, 1)
    d.set_int('y2.label.font', f.fonts['en'])
    d.set_float('y2.label.pt', 8)
    d.set_int('y2.label.decPlaces', 1)
    d.set_int('y2.label.numFormat', 1)
    d.set_float('y2.thickness', 0.55)
    d.set_float('y2.tickthickness', 0.55)
    d.set_float('y2.ticklength', 1.8)
    d.set_int('y.showAxes', 3)
    d.set_int('y.showLabels', 3)
    f.text(d, 'Y2Title', 154.2, 90.0, r'折减系数 \f:Times New Roman(\i(α)\-(g))', 8, rotate=90)
    f.anchor_legend(
        d,
        [
            (request,   r'请求 \f:Times New Roman(\i(U)\-(req))'),
            (feasible,  r'可行 \f:Times New Roman(\i(U)\-(Σ))'),
            (authority, r'折减 \f:Times New Roman(\i(α)\-(g))'),
        ],
        corner='ur', pt=7.0, inset_x=1.4, inset_y=1.2,
    )
    f.caption(d, 'd', '重载转矩缺口与参考折减系数响应', 123.0, x=120.5, pt=8.0)
    return f.export()


def main():
    require_interactive_origin_context()
    out = ROOT / '工作记录' / 'native_exports'
    target = ROOT / 'Origin_可编辑图2至图4_电气工程学报.opju'
    with origin_job_slot(job_kind='render', wait_report_interval=30):
        with OriginSession(keep_open=False) as session:
            op = session.op
            states = []
            for fun in [fig2, fig3, fig4]:
                states.append(fun(op, out))
                print('EXPORTED', fun.__name__, flush=True)
            assert op.save(str(target))
            dump(
                out / 'origin_verify_report.json',
                {
                    'environment': session.environment.to_dict(),
                    'figures': states,
                    'project_file': str(target),
                    'visual_qa': 'pending',
                },
            )
    print('ORIGIN_ALL_DONE:', target, flush=True)


if __name__ == '__main__':
    main()
