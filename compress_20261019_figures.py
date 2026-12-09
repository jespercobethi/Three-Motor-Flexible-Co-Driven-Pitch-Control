"""Compact single-column native figures; immutable frozen curve arrays."""
from pathlib import Path
import importlib.util,sys,json,hashlib,re
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D
from PIL import Image

BASE=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/本土化改写与期刊排版_20261015')
ROOT=BASE/'五千字压缩与单栏图表_20261019/figures'
SOURCE=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/终审定稿_20261015/source_snapshot/绘图数据/Origin期刊重绘_20261015')
SKILL=Path('C:/Users/xuan1/.codex/skills/nature-figure/scripts')
sys.path[:0]=[str(SOURCE/'tools'),str(SKILL)]
from native_data import load_data
from audit_panel_alignment import require_matplotlib_panel_alignment
for f in ('simsun.ttc','times.ttf','timesi.ttf','timesbd.ttf'):font_manager.fontManager.addfont('C:/Windows/Fonts/'+f)
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':7.5,'axes.labelsize':7.5,
 'xtick.labelsize':7.5,'ytick.labelsize':7.5,'legend.fontsize':7.5,'axes.linewidth':.75,
 'svg.fonttype':'none','pdf.fonttype':42,'mathtext.fontset':'custom','mathtext.rm':'Times New Roman',
 'mathtext.it':'Times New Roman:italic','path.simplify':False,'agg.path.chunksize':0,'axes.unicode_minus':True,
 'figure.facecolor':'white','savefig.facecolor':'white'})
native=BASE/'图1至图5_术语统一重绘_20261015/visio/tools/build_editable_schematics.py'
sys.path.append('C:/Users/xuan1/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/Lib/site-packages')
spec=importlib.util.spec_from_file_location('schematic_native',native)
sm=importlib.util.module_from_spec(spec);spec.loader.exec_module(sm)
from reportlab import rl_config
rl_config.useA85=0
MM=72/25.4
data=load_data(SOURCE);before=data['metadata'];report=[]
ST=[dict(color='#606060',ls=(0,(4,2)),lw=.75),dict(color='black',ls='-',lw=.75),dict(color='#999999',ls=(0,(1,2)),lw=.75)]
GRAYS=['black','#555555','#999999']

def text(s,x,y,t,align='center',size=7.5,gid=''):
    s.text(x*MM,y*MM,t,align=align,size=size,gid=gid)
def edge(s,pts,arrow=False,dash=False,gid=''):
    s.poly([(x*MM,y*MM) for x,y in pts],width=.75,arrow=arrow,dash=(2,2) if dash else None,gid=gid)
def block(s,xy,lines,gid):
    x,y,w,h=xy;s.rect(x*MM,y*MM,w*MM,h*MM,width=.75,gid=gid)
    dy=3.3;start=y+h/2-(len(lines)-1)*dy/2+.8
    for j,line in enumerate(lines):text(s,x+w/2,start+j*dy,line,gid=gid)
def mathparts(*p):
    ans=sm.expression(*p)
    for q in ans:
        if q['size']<6.5:q['size']=6.5
    return ans
def schematic_export(s,out,n):
    sm.ROOT=out;s.name=f'fig{n}';r=s.export()
    svg=out/f'fig{n}.svg';st=svg.read_text(encoding='utf8').replace('refX="4.7"','refX="5"');svg.write_text(st,encoding='utf8')
    report.append({'journal':out.name,'figure':n,'width_mm':s.w/MM,'height_mm':s.h/MM,'font_pt':7.5,'subscript_pt':6.5,'kind':'native editable schematic'})

def schematics(out,w):
    s=sm.Scene('fig1',w*MM,55*MM);shaft=w-15
    for i,y in enumerate((8,24,40),1):
        block(s,(2,y-4,12,8),[f'电机{i}'],f'motor{i}')
        text(s,8,y+8,mathparts(sm.mathsym('θ',i),', ',sm.mathsym('ω',i)),gid=f'rotor{i}')
        edge(s,[(14,y),(22,y)])
        block(s,(22,y-4,12,8),[mathparts(sm.mathsym('N',i),':1')],f'reducer{i}')
        edge(s,[(34,y),(37,y),(37,y-2)])
        # Parallel spring / damper branches rejoin the common blade shaft.
        end=shaft-2;cx=(38+end)/2
        zig=[(37,y-2),(38,y-2)]+[(38+(end-38)*j/8,y-2+(.8 if j%2 else -.8)) for j in range(1,8)]+[(end,y-2),(end,y),(shaft,y)]
        edge(s,zig);edge(s,[(37,y),(37,y+3),(cx-1.5,y+3)])
        edge(s,[(cx-1.5,y+1.8),(cx-1.5,y+4.2)])
        edge(s,[(cx-2.5,y+1.8),(cx+1.5,y+1.8),(cx+1.5,y+4.2),(cx-2.5,y+4.2)])
        edge(s,[(cx+1.5,y+3),(end,y+3),(end,y)])
        text(s,cx,y-5,mathparts(sm.mathsym('k',i)))
        text(s,cx,y+7,mathparts(sm.mathsym('c',i)))
        text(s,shaft+2,y-2,mathparts(sm.mathsym('τ',i)))
    edge(s,[(shaft,8),(shaft,40)]);edge(s,[(shaft,24),(w-11,24)])
    block(s,(w-11,6,8,36),list('共同叶片'),'blade')
    text(s,w-7,38,mathparts(sm.mathsym('β'),', ',sm.mathsym('ν')))
    edge(s,[(w-13,50),(w-7,50),(w-7,42)],arrow=True)
    text(s,w/2,53,mathparts('叶片侧外负载 ',sm.mathsym('M','load'),'(t)'))
    # Mixed Chinese mathparts must use SimSun instead of Latin for Chinese.
    for item in s.items:
        if item['kind']=='text':
            for p in item['parts']:
                if re.search('[\u4e00-\u9fff]',p['text']):p['font']='SimSun'
    schematic_export(s,out,1)

    s=sm.Scene('fig2',w*MM,65*MM)
    scale=(w-14)/54
    def X(x):return 7+(x-7)*scale
    boxes={'M':(X(10),8,20*scale,14),'P':(X(37),8,24*scale,14),
           'A':(X(10),29,51*scale,13),'L':(X(10),47,24*scale,10),'G':(X(40),47,21*scale,10)}
    text(s,w/2,2.6,'控制器：测量、参考、上报能力及名义参数',size=7)
    labels={'M':['上层运动环','ESO与参考折减'],'P':['角动量差重构','柔性传动预测'],
       'A':['指令可行集与总给定裁剪','受约束QP：动态/同外环静态'],
       'L':['本地驱动','电流/电压限幅'],'G':['三电机共驱','14状态机电模型']}
    for k,b in boxes.items():block(s,b,labels[k],k)
    edges=[([(X(30),15),(X(37),15)],False),
      ([(X(20),22),(X(20),29)],False), ([(X(49),22),(X(49),29)],False),
      ([(X(22),42),(X(22),47)],False), ([(X(34),52),(X(40),52)],False),
      ([(X(10),35),(X(5),35),(X(5),15),(X(10),15)],True),
      ([(X(61),52),(w-1,52),(w-1,4.8),(X(20),4.8),(X(20),8)],True),
      ([(X(49),4.8),(X(49),8)],True)]
    for pts,dash in edges:edge(s,pts,arrow=True,dash=dash)
    # The only shared junction is the explicitly branched measured-feedback bus.
    s.rect(X(8)*MM,7*MM,(X(63)-X(8))*MM,36*MM,width=.45,dash=(2,2),fill=None,gid='controller-boundary')
    text(s,w/2,63,'仅对象/评价：真实参数、实际转矩',size=7.5)
    schematic_export(s,out,2)

def style(ax,has_time=True):
    ax.tick_params(direction='in',top=False,right=False,length=2.1,width=.75,pad=1.5)
    for sp in ('top','right'):ax.spines[sp].set_visible(False)
    if has_time:ax.set(xlim=(0,6),xticks=(0,2,4,6))
def full_line(ax,frame,x,y,label,**kw):
    a=frame[x].to_numpy(copy=True);b=frame[y].to_numpy(copy=True)
    line,=ax.plot(a,b,label=label,**kw)
    assert np.array_equal(line.get_xdata(),a) and np.array_equal(line.get_ydata(),b)
    return {'field':y,'rows':len(a),'all_values_exact':True,'x_sha256':hashlib.sha256(a.tobytes()).hexdigest(),'y_sha256':hashlib.sha256(b.tobytes()).hexdigest()}
def save(fig,out,n,series,letters):
    fig.canvas.draw()
    require_matplotlib_panel_alignment(fig,json_out=out/f'fig{n}.alignment.json',overlay_svg=out/f'fig{n}.alignment.svg',tolerance_pt=1.5,gutter_tolerance_pt=1.5,strict=True,panel_ids=list(letters),column_groups=[list(letters)])
    # Check every visible text box against the exact final canvas.
    rd=fig.canvas.get_renderer();outside=[]
    for t in fig.findobj(mpl.text.Text):
        if not t.get_visible() or not t.get_text():continue
        bb=t.get_window_extent(rd)
        if bb.x0<-.6 or bb.y0<-.6 or bb.x1>fig.bbox.width+.6 or bb.y1>fig.bbox.height+.6:outside.append(t.get_text())
    assert not outside, (n,outside)
    for ext in ('svg','pdf'):fig.savefig(out/f'fig{n}.{ext}')
    fig.savefig(out/f'fig{n}.png',dpi=600);fig.savefig(out/f'fig{n}.preview.png',dpi=300)
    report.append({'journal':out.name,'figure':n,'width_mm':fig.get_figwidth()*25.4,'height_mm':fig.get_figheight()*25.4,'font_pt':7.5,'series':series,'canvas_clipping':outside})
    plt.close(fig)

def plots(out,w):
    fig=plt.figure(figsize=(w/25.4,50/25.4));series=[]
    for j,key in enumerate(('fig3a_angle','fig3b_share')):
        bottom=(33 if j==0 else 10);ax=fig.add_axes([10/w,bottom/50,(w-13)/w,11/50]);style(ax,False)
        row=data['raw'][key].iloc[0];est,lo,hi=(float(row[k]) for k in ('Estimate','CI Low','CI High'))
        ax.errorbar(est,0,xerr=[[est-lo],[hi-est]],fmt='o',ms=2.8,color='black',elinewidth=.75,capsize=2)
        ax.plot([0,0],[-.7,.35],color='.65',ls='--',lw=.75)
        ax.set(ylim=(-1,1),yticks=[],xlim=(-16,8) if j==0 else (-450,20),xticks=(-16,-8,0,8) if j==0 else (-400,-200,0))
        ax.text(.5,.96,f'{est:.3f} [{lo:.3f}, {hi:.3f}]'.replace('-','−'),transform=ax.transAxes,ha='center',va='top',fontsize=7.5)
        ax.set_xlabel('配对差/(10⁻⁶°)' if j==0 else '配对差/(N·m)',labelpad=1)
        fig.text((10+(w-13)/2)/w,(25 if j==0 else 2)/50,f'({"ab"[j]})',ha='center',va='center')
        series.append({'field':key,'estimate':est,'low':lo,'high':hi,'frozen_endpoints_exact':True})
    save(fig,out,3,series,'ab')
    fig=plt.figure(figsize=(w/25.4,65/25.4));series=[]
    for j,b in enumerate((39,12)):
        ax=fig.add_axes([14/w,b/65,(w-17)/w,19/65]);style(ax)
        fields=[('StaticAngle','静态',ST[0]),('DynamicAngle','动态',ST[1]),('Reference','原始参考',ST[2])] if j==0 else [('StaticShare_kNm','静态',ST[0]),('DynamicShare_kNm','动态',ST[1])]
        for field,label,st in fields:series.append(full_line(ax,data['plot4'],'Time',field,label,**st))
        ax.set_ylabel('叶片角度/(°)' if j==0 else '比例偏差RMS/(kN·m)',labelpad=2)
        ax.set(ylim=(0,3) if j==0 else (0,6),yticks=(0,1,2,3) if j==0 else (0,2,4,6))
        if j==0:
            ax.tick_params(labelbottom=False)
            fig.legend(*ax.get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.56,1.002),ncol=3,frameon=False,handlelength=1.15,columnspacing=.65,handletextpad=.3,borderaxespad=0)
        else:ax.set_xlabel('时间/s',labelpad=1)
        fig.text((14+(w-17)/2)/w,(35 if j==0 else 2)/65,f'({"ab"[j]})',ha='center',va='center')
    save(fig,out,4,series,'ab')
    for n,kinds in ((5,('dynamic','static','share')),(6,('bounds','eta','error'))):
        fig=plt.figure(figsize=(w/25.4,85/25.4));series=[]
        for j,(b,kind) in enumerate(zip((62,37,12),kinds)):
            ax=fig.add_axes([14/w,b/85,(w-17)/w,18/85]);style(ax)
            if j<2:ax.tick_params(labelbottom=False)
            else:ax.set_xlabel('时间/s',labelpad=1)
            fig.text((14+(w-17)/2)/w,(b-3.8 if j<2 else 2)/85,f'({"abc"[j]})',ha='center',va='center')
            if kind in ('dynamic','static'):
                ax.set(ylim=(-20,120),yticks=(0,40,80,120),ylabel='支路转矩/(kN·m)')
                for branch in (1,2,3):series.append(full_line(ax,data['plot5'+kind],'Time',f'Target{branch}',f'支路{branch}目标',color=GRAYS[branch-1],ls=(0,(4,2)),lw=.75))
                for branch in (1,2,3):series.append(full_line(ax,data['plot5'+kind],'Time',f'Tau{branch}',f'支路{branch}',color=GRAYS[branch-1],ls='-',lw=.75))
                if j==0:fig.legend([Line2D([],[],color=c,lw=.75) for c in GRAYS],['支路1','支路2','支路3'],loc='upper center',bbox_to_anchor=(.56,1.002),ncol=3,frameon=False,handlelength=1.1,columnspacing=.7,handletextpad=.3,borderaxespad=0)
            elif kind=='bounds':
                ax.set(ylim=(-15,60),yticks=(0,30,60),ylabel='第三支路指令/(kN·m)')
                for (field,label),st in zip((('U3','指令'),('Upper3','上界'),('Lower3','下界')), (ST[1],ST[0],ST[2])):series.append(full_line(ax,data['control_dynamic'],'Time',field,label,**st))
                fig.legend(*ax.get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.56,1.002),ncol=3,frameon=False,handlelength=1.1,columnspacing=.7,handletextpad=.3,borderaxespad=0)
            else:
                field,frame_key,ylabel,lim,ticks={'share':('Share_kNm','plot5','比例偏差RMS/(kN·m)',(0,14),(0,6,12)),
                  'eta':('Eta','control_','',(.25,1.12),(.4,.7,1)),
                  'error':('AngleError','plot5','角度误差/(°)',(-1.1,.5),(-.8,-.4,0,.4))}[kind]
                ax.set(ylim=lim,yticks=ticks,ylabel=ylabel)
                if kind=='eta':
                    fig.text(4/w,(b+7.7)/85,'速率折减系数',fontfamily='SimSun',rotation=90,ha='center',va='center')
                    fig.text(4/w,(b+17.2)/85,'η',fontfamily='Times New Roman',fontstyle='italic',rotation=90,ha='center',va='center')
                for meth,label,st in (('static','静态',ST[0]),('dynamic','动态',ST[1])):series.append(full_line(ax,data[frame_key+meth],'Time',field,label,**st))
                if kind=='share':ax.legend(loc='upper right',frameon=False,ncol=2,handlelength=1.1,columnspacing=.6,handletextpad=.3,borderaxespad=.2)
            ax.yaxis.labelpad=2
        save(fig,out,n,series,'abc')

for j,w in (('drive',77),('ateee',68)):
    out=ROOT/j;out.mkdir(parents=True,exist_ok=True);schematics(out,w);plots(out,w)
assert load_data(SOURCE)['metadata']==before
(ROOT/'figure_manifest.json').write_text(json.dumps({'source':before,'source_hashes_unchanged':True,'smoothing':False,'resampling':False,'path_simplification':False,'main_font_pt':7.5,'curve_width_pt':.75,'records':report},ensure_ascii=False,indent=2),encoding='utf8')
print('PASS: 12 compact figures, every original curve point and CI endpoint preserved.')
