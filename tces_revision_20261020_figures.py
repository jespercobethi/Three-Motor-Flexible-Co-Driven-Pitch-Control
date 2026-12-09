"""Legend/label revision using the original contracted time histories only."""
from tces_revision_20261020_context import ROOT
from pathlib import Path
import sys,json,hashlib
sys.path.insert(0,str(ROOT/'plot_runtime'))
sys.path.insert(0,'D:/Three motors journal/paper/template_format_20261013/电气传动模板版/三次审阅与图件精修_20261015/tools/figure_vendor')
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.lines import Line2D

DATA_ROOT=Path('D:/Three motors journal/paper/template_format_20261013/电气传动模板版/终审定稿_20261015/source_snapshot/绘图数据/Origin期刊重绘_20261015')
SKILL=Path('C:/Users/xuan1/.codex/skills/nature-figure/scripts')
sys.path[:0]=[str(DATA_ROOT/'tools'),str(SKILL)]
from native_data import load_data
from audit_panel_alignment import require_matplotlib_panel_alignment
OUT=ROOT/'figures';OUT.mkdir(exist_ok=True)
for name in ('simsun.ttc','times.ttf','timesi.ttf','timesbd.ttf'):font_manager.fontManager.addfont('C:/Windows/Fonts/'+name)
mpl.rcParams.update({'font.family':['Times New Roman','SimSun'],'font.size':7.5,'axes.labelsize':7.5,'xtick.labelsize':7.5,'ytick.labelsize':7.5,'legend.fontsize':7.5,'axes.linewidth':.75,'svg.fonttype':'none','pdf.fonttype':42,'mathtext.fontset':'custom','mathtext.rm':'Times New Roman','mathtext.it':'Times New Roman:italic','path.simplify':False,'agg.path.chunksize':0,'axes.unicode_minus':True,'figure.facecolor':'white','savefig.facecolor':'white'})
W,H=77,90
GRAYS=['black','#555555','#999999']
ST={'static':dict(color='#606060',ls=(0,(4,2)),lw=.75),'dynamic':dict(color='black',ls='-',lw=.75)}

def make(n,data):
    fig=plt.figure(figsize=(W/25.4,H/25.4));axes=[];series=[]
    bottoms=(63,38,13);height=16
    specs=[('dynamic','(a) 动态分配支路转矩'),('static','(b) 同外环静态分配支路转矩'),('share','(c) 瞬时比例偏差RMS')] if n==5 else [('bounds','(a) 第三支路指令与有效界'),('eta','(b) 速率折减系数'),('error','(c) 叶片角度误差')]
    def line(ax,frame,field,label,**style):
        x=frame['Time'].to_numpy(copy=True);y=frame[field].to_numpy(copy=True)
        l,=ax.plot(x,y,label=label,**style)
        assert np.array_equal(l.get_xdata(),x) and np.array_equal(l.get_ydata(),y)
        series.append({'panel':len(axes)-1,'field':field,'rows':len(x),'label':label,'all_values_exact':True,'xy_sha256':hashlib.sha256(np.column_stack([x,y]).tobytes()).hexdigest()})
    for j,((kind,title),b) in enumerate(zip(specs,bottoms)):
        ax=fig.add_axes([14/W,b/H,60/W,height/H]);axes.append(ax)
        ax.set(xlim=(0,6),xticks=(0,2,4,6));ax.tick_params(direction='in',length=2.5,width=.75,pad=1.5,top=False,right=False)
        ax.spines['top'].set_visible(False);ax.spines['right'].set_visible(False)
        if j<2:ax.tick_params(labelbottom=False)
        else:ax.set_xlabel('时间/s',labelpad=1)
        fig.text(44/W,(b-3.6 if j<2 else 2.1)/H,title,ha='center',va='center',fontsize=7.5)
        if kind in ('dynamic','static'):
            ax.set(ylim=(-20,120),yticks=(0,40,80,120),ylabel='支路转矩/(kN·m)')
            frame=data['plot5'+kind]
            for branch in (1,2,3):line(ax,frame,f'Target{branch}',f'支路{branch}目标',color=GRAYS[branch-1],ls=(0,(4,2)),lw=.75)
            for branch in (1,2,3):line(ax,frame,f'Tau{branch}',f'支路{branch}实际转矩',color=GRAYS[branch-1],ls='-',lw=.75)
        elif kind=='bounds':
            ax.set(ylim=(-15,60),yticks=(0,30,60),ylabel='第三支路指令/(kN·m)')
            for field,label,style in [('U3','指令',ST['dynamic']),('Upper3','上界',ST['static']),('Lower3','下界',dict(color='#999999',ls=(0,(1,2)),lw=.75))]:line(ax,data['control_dynamic'],field,label,**style)
        else:
            field,key,yl,lim,yt={'share':('Share_kNm','plot5','比例偏差RMS/(kN·m)',(0,14),(0,6,12)),'eta':('Eta','control_',r'速率折减系数 $\eta$',(.25,1.12),(.4,.7,1)),'error':('AngleError','plot5','角度误差/(°)',(-1.1,.5),(-.8,-.4,0,.4))}[kind]
            ax.set(ylim=lim,yticks=yt,ylabel=yl)
            if kind=='eta':ax.yaxis.label.set_fontfamily('SimSun')
            for method,label in [('static','静态'),('dynamic','动态')]:line(ax,data[key+method],field,label,**ST[method])
        ax.yaxis.labelpad=2
    if n==5:
        fig.legend([Line2D([],[],color=c,lw=.75) for c in GRAYS],['支路1','支路2','支路3'],loc='center',bbox_to_anchor=(44/W,87.5/H),ncol=3,frameon=False,handlelength=1.6,columnspacing=.9,handletextpad=.4,borderaxespad=0)
        fig.legend([Line2D([],[],color='black',ls='-',lw=.75),Line2D([],[],color='black',ls=(0,(4,2)),lw=.75)],['实际转矩','比例目标'],loc='center',bbox_to_anchor=(44/W,83.5/H),ncol=2,frameon=False,handlelength=2,columnspacing=1.2,handletextpad=.4,borderaxespad=0)
        axes[2].legend(loc='upper right',frameon=False,ncol=2,handlelength=1.3,columnspacing=.6,handletextpad=.3,borderaxespad=.15)
    else:
        fig.legend(*axes[0].get_legend_handles_labels(),loc='center',bbox_to_anchor=(44/W,85.8/H),ncol=3,frameon=False,handlelength=1.5,columnspacing=.8,handletextpad=.4,borderaxespad=0)
        fig.legend([Line2D([],[],**ST['static']),Line2D([],[],**ST['dynamic'])],['静态','动态'],loc='center',bbox_to_anchor=(44/W,56/H),ncol=2,frameon=False,handlelength=1.7,columnspacing=1.1,handletextpad=.4,borderaxespad=0)
    fig.canvas.draw()
    require_matplotlib_panel_alignment(fig,json_out=OUT/f'fig{n}.alignment.json',overlay_svg=OUT/f'fig{n}.alignment.svg',tolerance_pt=1.5,gutter_tolerance_pt=1.5,strict=True,panel_ids=list('abc'),column_groups=[['a','b','c']])
    fig.savefig(OUT/f'fig{n}.pdf')
    fig.savefig(OUT/f'fig{n}.svg')
    fig.savefig(OUT/f'fig{n}.png',dpi=600);fig.savefig(OUT/f'fig{n}.preview.png',dpi=300)
    plt.close(fig)
    return {'figure':n,'series':series,'panels':specs}

if __name__=='__main__':
    data=load_data(DATA_ROOT);before=data['metadata']
    outputs=[make(5,data),make(6,data)]
    assert sum(len(x['series']) for x in outputs)==21
    assert load_data(DATA_ROOT)['metadata']==before
    (OUT/'data_and_style_verification.json').write_text(json.dumps({'backend':'Python/matplotlib','claim':'Same first heavy-load paired response; legend clarification only','archetype':'quantitative grid','size_mm':[W,H],'font_pt':7.5,'all_source_hashes_unchanged':True,'source_data':before['sources'],'all21_series_values_exact':True,'smoothing':False,'resampling':False,'rows_omitted':0,'figures':outputs},ensure_ascii=False,indent=2),encoding='utf8')
    print('RENDERED: 2 figures, all 21 series and original source hashes preserved')
