"""Editable Origin figures from immutable tables; no fitting or statistics."""
from pathlib import Path
import argparse,json,hashlib,re,sys,math,shutil
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data'
sys.path.insert(0,str(Path.home()/'.codex/editaplot/runtime/src'))
from origin_sciplot.origin_backend.execution_context import require_interactive_origin_context
from origin_sciplot.origin_backend.job_queue import origin_job_slot
from origin_sciplot.origin_backend.session import OriginSession
from origin_sciplot.origin_backend.export_utils import export_graph
from origin_sciplot.origin_backend.verify_utils import read_layer_geometry_percent,verify_plot_color

BLACK='#000000';DARK='#444444';MID='#777777';LIGHT='#A0A0A0';WIDTH=156.

def dump(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def table(name):return pd.read_csv(DATA/name,float_precision='round_trip')
def sheet(op,name,df):
    s=op.new_sheet('w',name);s.from_df(df,addindex=False)
    for c in df.select_dtypes(include=[np.number]):
        assert np.array_equal(np.asarray(s.to_list(c),dtype=float),df[c].to_numpy(dtype=float),equal_nan=True),(name,c)
    return s
def mixed(t):
    return ''.join(v if re.search('[\u4e00-\u9fff]',v) else r'\f:Times New Roman('+v+')' for v in re.findall('[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+',t))

class Figure:
    def __init__(self,op,n,height,out):
        self.op,self.n,self.h,self.out=op,n,height,out
        self.g=op.new_graph('Fig'+str(n),template='Line');self.g.activate()
        assert op.lt_exec(f'page.updatetoprinter=0;page.kar=0;page.width=({WIDTH}/25.4)*page.resx;page.height=({height}/25.4)*page.resy;doc -uw;')
        self.g.set_int('background',op.ocolor('#FFFFFF'))
        self.pw=op.lt_float('page.width');self.ph=op.lt_float('page.height')
        self.fonts={'cn':int(op.lt_float('font(宋体)')),'en':int(op.lt_float('font(Times New Roman)'))}
        assert all(v>0 for v in self.fonts.values())
        self.layers=[];self.texts=[];self.series=[];self.guides=[];self.legends=[]
        op.set_show(True)

    def text(self,lay,name,x,y,t,pt=8,west=False,rotate=0,align='center',color=BLACK):
        pt=round(pt*2)/2
        lay.activate();assert lay.obj.LT_execute(f'label -n {name} "X";')
        a=lay.label(name);assert a is not None
        a.text=t if west or '\\' in t else mixed(t)
        a.set_int('font',self.fonts['en' if west else 'cn']);a.set_float('fsize',pt)
        a.set_int('bold',0);a.set_int('background',0);a.set_int('color',self.op.ocolor(color));a.set_int('attach',1)
        if rotate:a.set_float('rotate',rotate)
        self.op.lt_exec('doc -uw;')
        w=a.get_float('width');h=a.get_float('height')
        a.set_float('left',x/WIDTH*self.pw-(w/2 if align=='center' else w if align=='right' else 0))
        a.set_float('top',y/self.h*self.ph-h/2)
        self.texts.append((lay,name,a,t,pt));return a

    def layer(self,rect,xlim,ylim,xstep=1,ystep=1,xlog=False,ylog=False,xlabels=True,ylabels=True,xtitle='',ytitle='',ydec=0,xdec=0):
        a=self.g[0] if not self.layers else self.g.add_layer(0);a.activate()
        for name in ['legend','xb','yl','xt','yr']:
            o=a.label(name)
            if o is not None:o.remove()
        left,top,width,height=rect;a.set_int('unit',1);a.set_int('fixed',1)
        for prop,val in [('left',left/WIDTH*100),('top',top/self.h*100),('width',width/WIDTH*100),('height',height/self.h*100),('factor',1)]:a.set_float(prop,val)
        a.axis('x').scale='log10' if xlog else 'linear';a.axis('y').scale='log10' if ylog else 'linear'
        a.xlim=(*xlim,xstep);a.ylim=(*ylim,ystep)
        for axis in ['x','y','x2','y2']:
            for prop,val in [('showGrids',0),('showAxes',0),('ticks',0),('minorTicks',0)]:a.set_int(axis+'.'+prop,val)
            a.set_float(axis+'.thickness',.55);a.set_float(axis+'.tickthickness',.55);a.set_float(axis+'.ticklength',1.8)
        for axis,show in [('x',xlabels),('y',ylabels)]:
            a.set_int(axis+'.showAxes',1 if axis=='x' or ylabels else 0)
            a.set_int(axis+'.ticks',1 if show else 0)
            for prop in ['showLabels','showlabel','label.show']:a.set_int(axis+'.'+prop,int(show))
            a.set_int(axis+'.label.font',self.fonts['en']);a.set_float(axis+'.label.pt',8)
            a.set_int(axis+'.label.type',1);a.set_int(axis+'.label.numFormat',1)
            a.set_int(axis+'.label.decPlaces',xdec if axis=='x' else ydec)
        if xlog:a.set_int('x.minorTicks',8)
        if ylog:a.set_int('y.minorTicks',8)
        record={'object':a,'rect':rect,'xlim':xlim,'ylim':ylim,'xlog':xlog,'ylog':ylog}
        self.layers.append(record)
        if xtitle:self.text(a,f'XTitle{len(self.layers)}',left+width/2,top+height+6.0,xtitle,8)
        if ytitle:self.text(a,f'YTitle{len(self.layers)}',left-11,top+height/2,ytitle,8,rotate=90)
        return a

    def xy(self,a,x,y):
        s=next(s for s in self.layers if s['object'] is a);l,t,w,h=s['rect'];xmin,xmax=s['xlim'];ymin,ymax=s['ylim']
        fx=(math.log10(x/xmin)/math.log10(xmax/xmin)) if s['xlog'] else (x-xmin)/(xmax-xmin)
        fy=(math.log10(y/ymin)/math.log10(ymax/ymin)) if s['ylog'] else (y-ymin)/(ymax-ymin)
        return l+w*fx,t+h*(1-fy)

    def page_to_data(self,a,x,y):
        s=next(s for s in self.layers if s['object'] is a);l,t,w,h=s['rect'];xmin,xmax=s['xlim'];ymin,ymax=s['ylim']
        fx=(x-l)/w;fy=1-(y-t)/h
        return (xmin*(xmax/xmin)**fx if s['xlog'] else xmin+fx*(xmax-xmin),ymin*(ymax/ymin)**fy if s['ylog'] else ymin+fy*(ymax-ymin))

    def line(self,a,name,points,color=MID,width=.55,dash=0,page=False):
        a.activate()
        if page:points=[self.page_to_data(a,x,y) for x,y in points]
        for i,(u,v) in enumerate(zip(points[:-1],points[1:])):
            tag=f'{name}_{i}';c=self.op.ocolor(color)
            assert a.obj.LT_execute(f'draw -n {tag} -c {c} -w {width} -d {dash} -l {{{u[0]},{u[1]},{v[0]},{v[1]}}};{tag}.color={c};')
            self.guides.append({'layer':len(self.layers),'name':tag,'data_coordinates':[u,v],'color':color,'dash':dash,'width_pt':width})

    def key(self,a,name,x,y,t,color=BLACK,dash=0,pt=7.5):
        self.line(a,name,[(x,y),(x+7,y)],color,.75,dash,page=True)
        self.text(a,name+'Text',x+8.5,y,t,pt,align='left')

    def upper_right_legend(self, layer, entries, *, split=None, pt=7.5, inset=1.5):
        """Anchor linked, editable Origin legends inside the plotting area."""
        layer.activate()
        panel_index = next(i for i, item in enumerate(self.layers) if item['object'] is layer)
        left, top, width, height = self.layers[panel_index]['rect']
        plot_indices = {plot.lt_range(): i for i, plot in enumerate(layer.plot_list(), 1)}
        labels = [(plot_indices[plot.lt_range()], label) for plot, label in entries]
        columns = [('Legend', labels)]
        if split is not None:
            columns = [('Legend', labels[split:]), ('LegendLeft', labels[:split])]
        right_mm = left + width - inset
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
            w = legend.get_float('width')
            h = legend.get_float('height')
            assert w > 0 and h > 0, (self.n, panel_index, name, w, h)
            legend.set_float('left', right_mm / WIDTH * self.pw - w)
            legend.set_float('top', (top + inset) / self.h * self.ph)
            self.texts.append((layer, name, legend, legend_text, pt))
            self.legends.append((panel_index, legend, name, [label for _, label in items]))
            right_mm -= (w / self.pw * WIDTH) + 1.2

    def plot(self,a,s,y,x,color=BLACK,dash=0,width=.75,kind='l',symbol=2,size=3.5,filled=False,role='source'):
        a.activate();p=a.add_plot(s,y,x,type=kind);assert p is not None
        p.color=color;p.set_cmd(f'-w {round(width*500)}')
        if kind!='c':p.set_cmd(f'-d {dash}')
        if kind in ['s','y']:
            p.symbol_kind=symbol;p.symbol_size=size;p.symbol_interior=0 if filled else 2
        p.set_cmd(f'-c color({color})')
        arr=np.asarray(s.to_list(y),dtype='<f8')
        self.series.append({'layer_index':self.layers.index(next(v for v in self.layers if v['object'] is a)),'workbook':s.get_book().lname or s.get_book().name,'worksheet':s.name,'x':x,'y':y,'rows':len(arr),'sha256':hashlib.sha256(arr.tobytes()).hexdigest(),'color':color,'dash':dash,'kind':kind,'role':role,'object':p})
        return p

    def caption(self,a,letter,t,y,x=None,pt=8.3):
        s=next(s for s in self.layers if s['object'] is a);left,_,width,_=s['rect']
        self.text(a,'Panel'+letter,x if x is not None else left+width/2,y,f'({letter}) {t}',pt)

    def shade(self,a,start=2.70,end=3.25):
        s=next(s for s in self.layers if s['object'] is a);lo,hi=s['ylim']
        data=sheet(self.op,f'Band{self.n}_{len(self.layers)}',pd.DataFrame({'X':[start,end],'High':[hi,hi],'Low':[lo,lo]}))
        high=self.plot(a,data,'High','X','#EFEFEF',width=.02,role='display-only heavy-load band')
        low=self.plot(a,data,'Low','X','#EFEFEF',width=.02,role='display-only heavy-load band')
        high.set_fill_area(above=self.op.ocolor('#EFEFEF'),type=9,below=self.op.ocolor('#EFEFEF'))

    def export(self):
        self.g.activate();self.op.lt_exec('doc -uw;')
        state={'figure':self.n,'width_mm':WIDTH,'height_mm':self.h,'graph_name':self.g.name,'native_page_inches':[self.op.lt_float('page.width/page.resx'),self.op.lt_float('page.height/page.resy')],'layers':[],'texts':[],'series':[],'guides':self.guides,'legends':[],'raster_imports':False}
        assert abs(state['native_page_inches'][0]*25.4-WIDTH)<.3
        for rec in self.layers:
            a=rec['object'];geo=read_layer_geometry_percent(self.op,a)
            axes={q+'.'+p:float(a.get_float(q+'.'+p)) for q in ['x','y'] for p in ['from','to','type','label.pt','label.font','ticks','showAxes','showLabels','label.type']}
            if a.get_int('y.IndivScale')==1:
                axes.update({'y2.'+p:float(a.get_float('y2.'+p)) for p in ['from','to','type','label.pt','label.font','ticks']})
            state['layers'].append({'rect_mm':rec['rect'],'geometry':geo,'axes':axes})
        for a,name,obj,t,pt in self.texts:
            a.activate();info={k:float(obj.get_float(k)) for k in ['font','fsize','attach','left','top','width','height','rotate']}
            assert abs(info['fsize']-pt)<.05,(name,info['fsize'],pt)
            state['texts'].append({'name':name,'text':t,**info})
        for index, legend, name, entries in self.legends:
            left, top, width, height = self.layers[index]['rect']
            x = legend.get_float('left') / self.pw * WIDTH
            y = legend.get_float('top') / self.ph * self.h
            w = legend.get_float('width') / self.pw * WIDTH
            h = legend.get_float('height') / self.ph * self.h
            assert left < x and top < y and x + w < left + width and y + h < top + height, (self.n, index, name, x, y, w, h)
            state['legends'].append({'panel':chr(97+index),'name':name,'entries':entries,'rect_mm':[x,y,w,h]})
        for i,s in enumerate(self.series):
            p=s['object'];ss={k:v for k,v in s.items() if k!='object'}
            ss['color_readback']=verify_plot_color(self.op,p,s['color'],variable_name=f'__c_{self.n}_{i}')
            state['series'].append(ss)
        self.out.mkdir(parents=True,exist_ok=True);name=f'Fig{self.n}_Origin'
        export_graph(self.op,self.g,self.out/(name+'.png'),self.out/(name+'.pdf'),self.out/(name+'.tif'),raster_width=3685)
        assert self.g.save_fig(str(self.out/(name+'.svg')),type='svg')
        dump(self.out/(name+'_readback.json'),state);return state

def fig3(op,out):
    f=Figure(op,3,119,out)
    raw=table('branch_frequency_response.csv');s=sheet(op,'Frequency',raw)
    a=f.layer([16,4,132,39],(2,200),(0,4.8),xlog=True,xstep=1,ystep=1,xtitle=r'角频率 \f:Times New Roman(\i(ω) / (rad·s\+(-1)))',ytitle='幅值增益')
    specs=[('G_nom_mag',r'名义支路 \f:Times New Roman(|\i(G)\-(n)|)',BLACK,0),('G_stiff_mag','刚-轻支路 (k+25%, J−20%)',DARK,1),('G_soft_mag','柔-重支路 (k−25%, J+20%)',MID,2),('G_mismatch_mag','复频响差模',BLACK,3)]
    for i,(field,label,c,d) in enumerate(specs):
        f.plot(a,s,field,'w_rad_s',c,d,.9 if i in [0,3] else .75)
        f.key(a,'FreqKey'+str(i),20,8+i*3.8,label,c,d,7.5)
    for w,d in [(24,2),(30.43,1)]:f.line(a,'W'+str(int(w)),[(w,0),(w,4.8)],MID,.5,d)
    f.text(a,'Wc',76,7,r'\i(ω)\-(c)=24 rad/s',7.5,west=True)
    f.text(a,'Wd',111,7,r'\i(ω)\-(d)=30.43 rad/s',7.5,west=True)
    p=sheet(op,'Peak',pd.DataFrame({'X':[25.162],'Y':[3.841]}));f.plot(a,p,'Y','X',kind='s',size=3.8)
    f.text(a,'PeakLabel',118,13.5,'差模峰值3.841（25.16 rad/s）',7.5)
    f.caption(a,'a','参数摄动下柔性支路频域响应与复频响差模',54,x=82)
    e=table('error_decomposition_summary.csv');sheet(op,'ErrorSource',e);row=e.loc[e['group']=='All_N200'].iloc[0]
    fields=['obs_total_rms_Nm','obs_common_rms_Nm','obs_diff_rms_Nm','zoh30_diff_k_rms_Nm','pred30_diff_k_rms_Nm'];vals=[row[k] for k in fields]
    b=f.layer([16,65,58,33],(.5,5.5),(0,2280),xlabels=False,xstep=1,ystep=500,ytitle='误差 RMS / (N·m)')
    bars=sheet(op,'Decomposition',pd.DataFrame({'X':range(1,6),'Error':vals}))
    f.plot(b,bars,'Error','X',MID,kind='c',width=.55)
    names=['总重构','沿ρ分量','差模','30 ms\n保持','30 ms\n预测']
    for i,(v,t) in enumerate(zip(vals,names),1):
        xx,yy=f.xy(b,i,v);f.text(b,'BarVal'+str(i),xx,yy-2.2,f'{v:.0f}',7.6,west=True)
        for k,line in enumerate(t.split('\n')):f.text(b,f'Cat{i}_{k}',xx,102+k*3.1,line,7.4)
    f.caption(b,'b','斜投影分解与30 ms预测（批次A，N=200）',114,x=44.5,pt=7.8)
    c=f.layer([94,65,58,33],(8,31),(528,708),xstep=5,ystep=50,xtitle=r'预测时域 \f:Times New Roman(\i(T)\-(p) / ms)',ytitle='验证集比例偏差 RMS / (N·m)')
    for i,lam in enumerate([60,90,120,160]):
        data=table(f'grid_v2_lam{lam:03d}.csv');sheet(op,'GridSource'+str(lam),data)
        ok=data.loc[data['va_fail']==0,['Tp_ms','va_share']]
        w=sheet(op,'FeasibleGrid'+str(lam),ok)
        f.plot(c,w,'va_share','Tp_ms',[BLACK,DARK,BLACK,MID][i],i,width=.75,kind='y',symbol=[2,1,3,5][i],size=3.2)
        f.key(c,'LamKey'+str(i),96+(i%2)*28,58+(i//2)*3.5,f'λ={lam} rad/s',[BLACK,DARK,BLACK,MID][i],i,7.2)
    f.line(c,'LocalLimit',[(12,528),(12,708)],MID,.55,2)
    f.text(c,'LocalText',127,68,'刚-轻点：12 ms局部谱半径>1',7.0)
    selected=table('grid_v2_lam120.csv').loc[lambda t:t['Tp_ms']==15,'va_share'].iloc[0]
    point=sheet(op,'Selected',pd.DataFrame({'X':[15.],'Y':[selected]}));f.plot(c,point,'Y','X',kind='s',symbol=3,size=5,filled=True,role='selected frozen point')
    f.text(c,'Chosen',114,96,'选定点：15 ms，λ=120',7.0)
    f.caption(c,'c','验证集性能与局部谱界（N=8）',114,x=123,pt=7.8)
    return f.export()

def fig4(op,out):
    f=Figure(op,4,84,out)
    df=table('summary_10methods_fresh_N200.csv');sheet(op,'SummaryRaw',df)
    a=f.layer([15,3,60,66],(.048,.218),(500,7500),xstep=.05,xdec=2,ylog=True,ystep=1,xtitle='桨距角跟踪 RMSE / (°)',ytitle='转矩比例偏差 RMS / (N·m)')
    # Native log scale remains authoritative; explicit data-positioned ticks keep
    # the same irregular major labels as the supplied figure.
    a.set_int('y.showLabels',0);a.set_int('y.showlabel',0);a.set_int('y.label.show',0);a.set_int('y.ticks',0);a.set_int('y.minorTicks',0)
    for v in [500,700,1000,1500,2000,3000,4000,6000]:
        xx,yy=f.xy(a,.048,v)
        f.text(a,'YTick'+str(v),13.5,yy,str(v),8,west=True,align='right')
        f.line(a,'YMark'+str(v),[(15,yy),(16.5,yy)],BLACK,.55,page=True)
    tx=[.142,.112,.130,.082,.082,.082,.082,.082,.082,.081]
    ty=[790,3250,2380,1700,1410,1150,970,695,840,575]
    names=['主从PI','偏差耦合','转矩均衡PI','静态WLS[10]','文献[7]方法','文献[11]方法','文献[12]方法','文献[13]方法','含等速惩罚法','动态预测分配法']
    methods=[]
    for i,row in df.iterrows():
        q=sheet(op,'Method'+str(i+1),pd.DataFrame({'X':[row.angle_rmse_mean_deg],'Y':[row.share_rms_mean_Nm]}))
        marker = f.plot(a,q,'Y','X',kind='s',size=4.6 if i==9 else 3.6,symbol=3 if i==9 else 2,filled=i==9)
        methods.append((marker, f'M{i+1} {names[i]}'))
        px,py=f.xy(a,row.angle_rmse_mean_deg,row.share_rms_mean_Nm);lx,ly=f.xy(a,tx[i],ty[i])
        if i!=0:f.line(a,'Leader'+str(i),[(px,py),(lx-1.2,ly)],LIGHT,.45,page=True)
        f.text(a,'MethodLabel'+str(i),lx,ly,f'M{i+1} ({row.share_rms_mean_Nm:.0f})',7.5,west=True,align='left')
    f.upper_right_legend(a, methods, split=5, pt=7)
    f.caption(a,'a','跟踪与协调综合对比（N=200）',81,x=45,pt=8)
    pair=table('paired_comparisons_v2_holm_fresh_N200.csv');sheet(op,'PairRaw',pair)
    b=f.layer([115,3,38,66],(-670,40),(.4,8.6),xstep=200,ystep=1,xtitle='配对差 / (N·m)')
    ids=['static_capacity_ladrc','he2024_adrc_cc','jing2023_dca','ma2025_hkelm','master_torque_pi','dynamic_v1_orig','kahsay2026_ido']
    labels=['静态WLS[10]','文献[7]方法','文献[11]方法','文献[12]方法','主从PI','含等速惩罚法','文献[13]方法']
    forest_axis = sheet(op, 'ComparatorAxis', pd.DataFrame({'Row':range(1,8),'Comparator':labels[::-1]}))
    forest_range = f'{forest_axis.lt_range(False)}!col({forest_axis.lt_col_index("Comparator")})'
    forest_legend = None
    for i,(key,label) in enumerate(zip(ids,labels)):
        row=pair.loc[(pair.comparator==key)&(pair.metric=='capacity_share_rms_Nm')].iloc[0];y=7-i
        q=sheet(op,'Interval'+str(i),pd.DataFrame({'X':[row.ci_lo_95,row.ci_hi_95],'Y':[y,y]}))
        m=sheet(op,'Mean'+str(i),pd.DataFrame({'X':[row.mean_diff],'Y':[y]}))
        interval = f.plot(b,q,'Y','X',width=.85)
        mean = f.plot(b,m,'Y','X',kind='s',size=3.4)
        if i == 0:
            forest_legend = [(mean,'配对平均差'), (interval,'95%置信区间')]
        for j,v in enumerate([row.ci_lo_95,row.ci_hi_95]):f.line(b,f'Cap{i}_{j}',[(v,y-.13),(v,y+.13)],BLACK,.75)
        _,yp=f.xy(b,row.mean_diff,y)
        if i==6:
            xp,_=f.xy(b,row.ci_lo_95,y);f.text(b,'Diff'+str(i),xp-1.6,yp,f'{row.mean_diff:.1f}',7.5,west=True,align='right')
        else:
            xp,_=f.xy(b,row.ci_hi_95,y);f.text(b,'Diff'+str(i),xp+1.4,yp,f'{row.mean_diff:.1f}',7.5,west=True,align='left')
    b.activate()
    assert b.obj.LT_execute(f'range forest_category={forest_range};axis -ps Y T forest_category;layer.y.TicksByData$="1 2 3 4 5 6 7";')
    b.set_int('y.showAxes',1)
    b.set_int('y.showLabels',1)
    b.set_int('y.ticks',1)
    b.set_int('y.label.font',f.fonts['cn'])
    b.set_float('y.label.pt',8)
    assert b.get_int('y.label.type') == 2
    f.text(b,'ComparatorTitle',86,36,'对照方法',8,rotate=90)
    f.line(b,'Zero',[(0,.4),(0,7.45)],MID,.55,1)
    f.upper_right_legend(b, forest_legend, pt=7)
    f.caption(b,'b','动态减对照的比例偏差RMS配对差',81,x=123,pt=7.5)
    return f.export()

def fig5(op,out):
    f=Figure(op,5,124,out)
    states=table('heavyload_states_all_points.csv');control=table('heavyload_control_all_points.csv')
    sheet(op,'HeavyStatesRaw',states);sheet(op,'HeavyControlRaw',control)
    # N.m -> kN.m is the only unit conversion for the plotted torque signals.
    plot=states.copy()
    for c in plot.columns:
        if c.endswith('_Nm'):plot[c]=plot[c]/1000
    ctl=control.copy()
    for c in ['Request_Nm','Feasible_Nm']:ctl[c]=ctl[c]/1000
    ss=sheet(op,'HeavyStatePlot',plot);cc=sheet(op,'HeavyControlPlot',ctl)
    a=f.layer([15,3,53,46],(0,6),(-.1,4.6),xstep=1,ystep=1,ydec=0,xtitle=r'时间 \f:Times New Roman(\i(t) / s)',ytitle=r'桨距角 \f:Times New Roman(\i(β) / (°))')
    f.shade(a)
    reference = f.plot(a,ss,'Reference_deg','Time',MID,2,.75)
    master = f.plot(a,ss,'Master_deg','Time',DARK,1,.75)
    dynamic = f.plot(a,ss,'Dynamic_deg','Time',BLACK,0,.9)
    governed = f.plot(a,cc,'Governed_deg','Time',MID,3,.75)
    f.upper_right_legend(a, [(reference,r'原始参考 \f:Times New Roman(\i(β)\-(ref))'), (governed,r'折减参考 \f:Times New Roman(\i(β)\-(g))'), (master,'主从PI'), (dynamic,'动态预测分配法')])
    f.text(a,'LoadText',40,19,'180 kN·m重载区间',7.0)
    f.caption(a,'a','典型重载算例桨距角跟踪响应',60,x=41.5,pt=8)
    b=f.layer([94,3,53,46],(0,6),(-16,100),xstep=1,ystep=20,xtitle=r'时间 \f:Times New Roman(\i(t) / s)',ytitle=r'叶片侧支路轴矩 \f:Times New Roman(\i(τ)\-(i) / (kN·m))')
    f.shade(b)
    specs=[('Tau1_Nm',BLACK,0,.85),('Tau2_Nm',DARK,1,.8),('Tau3_Nm',BLACK,3,.85),('Target1_Nm',MID,2,.75),('Target3_Nm',BLACK,2,.75)]
    torque_plots = [f.plot(b,ss,col,'Time',c,d,w) for col,c,d,w in specs]
    keys=[r'\f:Times New Roman(\i(τ)\-(1)) 实际',r'\f:Times New Roman(\i(τ)\-(2)) 实际',r'\f:Times New Roman(\i(τ)\-(3)) 实际',r'\f:Times New Roman(\i(ρ)\-(1,2)Σ\i(τ))',r'\f:Times New Roman(\i(ρ)\-(3)Σ\i(τ))']
    f.upper_right_legend(b, list(zip(torque_plots,keys)))
    f.line(b,'Derating',[(2,-16),(2,100)],MID,.5,2)
    label_x,label_y = f.xy(b,2.10,7.5)
    f.text(b,'DeratingText',label_x,label_y,'2 s降额',7.0,align='left')
    f.caption(b,'b','实际支路轴矩与目标比例',60,x=120.5,pt=8)
    c=f.layer([15,66,53,46],(0,6),(0,10),xstep=1,ystep=2,xtitle=r'时间 \f:Times New Roman(\i(t) / s)',ytitle='瞬时比例偏差 RMS / (kN·m)')
    f.shade(c)
    spec=[('Share_2_Nm','静态WLS[10] (1263 N·m)',DARK,2,.75),('Share_3_Nm','文献[12]方法 (936 N·m)',MID,1,.75),('Share_4_Nm','文献[13]方法 (872 N·m)',DARK,3,.75),('Share_5_Nm','动态预测分配法 (694 N·m)',BLACK,0,.9)]
    share_legend = [(f.plot(c,ss,field,'Time',col,dash,width),label) for field,label,col,dash,width in spec]
    f.upper_right_legend(c, share_legend, pt=7)
    f.caption(c,'c','叶片侧瞬时转矩比例偏差对比',122,x=41.5,pt=8)
    d=f.layer([94,66,53,46],(0,6),(-10,500),xstep=1,ystep=100,xtitle=r'时间 \f:Times New Roman(\i(t) / s)',ytitle='总转矩指令 / (kN·m)')
    f.shade(d)
    request = f.plot(d,cc,'Request_Nm','Time',DARK,1,.75)
    feasible = f.plot(d,cc,'Feasible_Nm','Time',BLACK,0,.9)
    authority=f.plot(d,cc,'Authority','Time',BLACK,3,.8)
    authority.set_cmd('-ay 2');d.set_int('y.IndivScale',1)
    d.axis('y2').set_limits(0,1.4,.2)
    d.set_int('y2.ticks',1);d.set_int('y2.minorTicks',0)
    for prop in ['showlabel','label.show']:d.set_int('y2.'+prop,1)
    d.set_int('y2.label.font',f.fonts['en']);d.set_float('y2.label.pt',8);d.set_int('y2.label.decPlaces',1);d.set_int('y2.label.numFormat',1)
    d.set_float('y2.thickness',.55);d.set_float('y2.tickthickness',.55);d.set_float('y2.ticklength',1.8)
    d.set_int('y.showAxes',3);d.set_int('y.showLabels',3)
    f.text(d,'Y2Title',154.2,89,r'折减系数 \f:Times New Roman(\i(α)\-(g))',8,rotate=90)
    f.upper_right_legend(d, [(request,r'请求 \f:Times New Roman(\i(U)\-(req))'), (feasible,r'可行 \f:Times New Roman(\i(U)\-(Σ))'), (authority,r'折减 \f:Times New Roman(\i(α)\-(g))')])
    f.caption(d,'d','转矩指令与参考折减系数',122,x=120.5,pt=8)
    return f.export()

def run(trial=False):
    require_interactive_origin_context()
    out=ROOT/'工作记录'/('pilot_native' if trial else 'native_exports')
    with origin_job_slot(job_kind='render',wait_report_interval=30):
        with OriginSession(keep_open=False) as session:
            op=session.op
            states=[]
            funcs=[fig3] if trial else [fig3,fig4,fig5]
            for fun in funcs:
                states.append(fun(op,out));print('EXPORTED',fun.__name__,flush=True)
            target=out/'pilot.opju' if trial else ROOT/'Origin_可编辑图3至图5.opju'
            assert op.save(str(target))
            dump(out/'origin_verify_report.json',{'environment':session.environment.to_dict(),'figures':states,'project_file':str(target),'visual_qa':'pending'})

def revise_legends(build_dir, baseline=None):
    require_interactive_origin_context()
    if baseline is None:
        baseline = ROOT/'Origin_可编辑图3至图5.opju'
    baseline_proof_path = ROOT/'工作记录'/'native_exports'/'origin_verify_report.json'
    baseline_proof = json.loads(baseline_proof_path.read_text(encoding='utf-8'))
    build_dir.mkdir(parents=True, exist_ok=False)
    working_copy = build_dir/'baseline.opju'
    shutil.copyfile(baseline, working_copy)
    out = build_dir/'native'
    target = build_dir/'Origin_可编辑图3至图5_图例修订.opju'
    states = {fig['figure']:fig for fig in baseline_proof['figures']}
    keep_books = {series['workbook'] for series in states[3]['series']}
    replace_books = {series['workbook'] for n in (4,5) for series in states[n]['series']}
    replace_books |= {'SummaryRaw', 'PairRaw', 'HeavyStatesR', 'HeavyStatesRaw', 'HeavyControl', 'HeavyControlRaw'}
    assert not keep_books.intersection(replace_books)
    with origin_job_slot(job_kind='render', wait_report_interval=30):
        with OriginSession(keep_open=False) as session:
            op = session.op
            assert op.open(str(working_copy), readonly=False, asksave=False)
            graphs = {graph.name:graph for graph in op.graph_list('p')}
            assert set(graphs) == {'Fig3','Fig4','Fig5'}, list(graphs)
            for name in ['Fig4','Fig5']:
                graphs[name].destroy()
            for book in list(op.pages('w')):
                if (book.lname or book.name) in replace_books:
                    book.destroy()
            for number, draw in [(4,fig4),(5,fig5)]:
                print(f'BUILD Fig{number}', flush=True)
                states[number] = draw(op, out)
                print(f'EXPORTED Fig{number}', flush=True)
            assert {graph.name for graph in op.graph_list('p')} == {'Fig3','Fig4','Fig5'}
            assert op.save(str(target))
            dump(out/'origin_verify_report.json', {
                'environment':session.environment.to_dict(), 'figures':list(states.values()),
                'project_file':str(target), 'baseline_sha256':hashlib.sha256(working_copy.read_bytes()).hexdigest(),
                'visual_qa':'pending',
            })
    print('PROJECT_SAVED', flush=True)

if __name__=='__main__':
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--trial', action='store_true')
    modes.add_argument('--revise-legends', type=Path)
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    if args.revise_legends:
        revise_legends(args.revise_legends, baseline=args.baseline)
    else:
        run(args.trial)
