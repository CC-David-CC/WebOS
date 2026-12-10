"""Render the two public figures from the published timings, aggregate receipts and live tariff.

Run with Python and Matplotlib from any directory. The default output is this directory.
"""
import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
FRESH, OUTPUT, PRIORITY = '#167477', '#244ca0', '#845121'
HOST49, HOST60 = '#216e81', '#6c4c91'
INK, MUTED, GRID = '#182a38', '#435868', '#dce3e9'

def setup(axis):
    axis.tick_params(length=0, labelcolor=INK, pad=6)
    axis.set_axisbelow(True)
    axis.grid(axis='x', color=GRID, linewidth=.75)
    for spine in axis.spines.values():
        spine.set_visible(False)

def label(axis, x, y, value):
    axis.annotate(value, (x,y), xytext=(5,0), textcoords='offset points',
                  ha='left', va='center', fontsize=10, color=INK, clip_on=False)

def speed_chart(study, tariff):
    rows=study['workers']
    fig, (left,right)=plt.subplots(1,2,figsize=(14,7.6),gridspec_kw={'width_ratios':[1.06,1]})
    fig.subplots_adjust(left=.205,right=.96,top=.78,bottom=.15,wspace=.16)
    fig.text(.022,.955,'Qwen4 worker speeds and prices',size=25,weight='bold',color=INK)
    fig.text(.022,.905,'Public API  ·  December 10, 2026  ·  14 slots across 5 hosts',color=MUTED,size=14)
    legend=[Line2D([],[],marker='o',lw=0,color=FRESH,label='Fresh input'),
            Line2D([],[],marker='s',lw=0,color=OUTPUT,label='Accepted output'),
            Patch(facecolor='#fff8ec',edgecolor=PRIORITY,hatch='///',label='Included GPU premium')]
    fig.legend(handles=legend,loc='upper left',bbox_to_anchor=(.015,.89),ncol=3,frameon=False,fontsize=11)
    left.set_title('Tokens per second per slot  ·  log scale',loc='left',size=13,pad=14)
    right.set_title('CC per token',loc='left',size=13,pad=14)
    for idx,row in enumerate(rows):
        price=tariff['groups'][row['model']]
        a,b=row['fresh_tps'],row['output_tps']
        left.plot([a,b],[idx,idx],color='#adbcc3',zorder=1,lw=2)
        for t,color,marker,off in [(a,FRESH,'o',(.0,-12)),(b,OUTPUT,'s',(.0,6))]:
            left.scatter(t,idx,color=color,marker=marker,s=43,zorder=2)
            left.annotate(f'{t:,.1f}',(t,idx),xytext=off,textcoords='offset points',ha='center',fontsize=9,color=color)
        for delta,k,prem,color in [(-.16,'evaluated','input_premium',FRESH),(.16,'accepted','output_premium',OUTPUT)]:
            y=idx+delta
            base=price[k]/tariff['units_per_cc']
            extra=price[prem]/tariff['units_per_cc']
            right.barh(y,base,height=.23,color=color)
            if extra:
                right.barh(y,extra,left=base,height=.23,color='#fff8ec',edgecolor=PRIORITY,hatch='///',linewidth=.7)
            label(right,base+extra,y,f'{base+extra:g}')
    left.set_xscale('log')
    left.set_xlim(5,3900)
    left.set_xticks([10,30,100,300,1000,3000],['10','30','100','300','1,000','3,000'])
    left.set_yticks(range(len(rows)),[r['model'].removeprefix('qwen4-')+'  ×'+str(r['slots']) for r in rows],fontsize=12)
    right.set_xlim(0,9.05);right.set_xticks([0,2,4,6,8]);right.set_yticks([])
    for ax in (left,right):
        setup(ax);ax.set_ylim(len(rows)-.45,-.68)
    fig.text(.022,.065,'Names take the qwen4- prefix. × gives independent slots. A slot served one request at a time in this study.',size=11,color=MUTED)
    fig.text(.022,.025,'Fresh prefill and output were timed separately on a short counting task. RAM and disk restore prices are in the rate table.',size=11,color=MUTED)
    return fig

def tip_chart(study):
    fig,axes=plt.subplots(1,2,figsize=(14,6.8),gridspec_kw={'width_ratios':[1,1]})
    fig.subplots_adjust(left=.16,right=.94,top=.71,bottom=.24,wspace=.48)
    fig.text(.025,.94,'What a saved /btw question cost',size=25,weight='bold',color=INK)
    fig.text(.025,.875,'Each case used the same 5,542-token WebOS log packet. Bills also include instructions, the question and the answer.',size=12,color=MUTED)
    fig.legend(handles=[Patch(facecolor=HOST49,label='llm-49'),Patch(facecolor=HOST60,label='llm-60')],
               loc='upper left',bbox_to_anchor=(.015,.845),frameon=False,ncol=2)
    sets=[('Same GPU · isolated restart tests',('warm','disk','replay'),('GPU still warm','Restored from disk','Checkpoint absent'),'restart'),
          ('Other processor · live API',('to_cpu_first','to_cpu_next','to_gpu_first','to_gpu_next'),
           ('/btw --cpu · first','/btw --cpu · next','/btw --gpu · first','/btw --gpu · next'),'handoff')]
    for ax,(title,keys,labels,group) in zip(axes,sets):
        ax.set_title(title,loc='left',size=14,pad=14)
        for j,k in enumerate(keys):
            for offset,host,color in [(-.17,'llm-49',HOST49),(.17,'llm-60',HOST60)]:
                charge=study[group][host][k]['cc']
                ax.barh(j+offset,charge-1,left=1,height=.24,color=color)
                label(ax,charge,j+offset,f'{charge:,}')
        ax.set_xscale('log');ax.set_xlim(1,85000);ax.set_xticks([10,100,1000,10000],['10','100','1,000','10,000'])
        ax.set_xlabel('Posted CC per question · log scale',labelpad=10,color=MUTED)
        ax.set_yticks(range(len(keys)),labels,fontsize=11)
        ax.set_ylim(len(keys)-.44,-.55);setup(ax)
    fig.text(.025,.10,'After a GPU restart, disk restore reread 0 log tokens on either host. A missing checkpoint reread all 5,542.',size=11,color=INK)
    fig.text(.025,.05,'Each production processor keeps its own prefix. The next question can reuse it. The two-pass GPU and one-pass CPU use different cache formats.',size=11,color=INK)
    return fig

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=HERE)
    parser.add_argument('--format',choices=['svg','png'],default='svg')
    args=parser.parse_args()
    study=json.loads((HERE/'worker-study-20261210.json').read_text())
    tariff=json.loads((HERE.parent.parent/'scripts/webos_inference/group-prices-20261210.json').read_text())
    if set(r['model'] for r in study['workers'])!=set(tariff['groups']) or tariff['id']!=study['tariff']:
        raise ValueError('Benchmark and tariff cover different workers')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.labelcolor':INK,
                         'text.color':INK,'svg.fonttype':'none','svg.hashsalt':'qwen4-worker-study-20261210'})
    figures = [
        ('worker-rates', speed_chart(study,tariff), 'Qwen4 worker speeds and prices',
         'Fresh input and accepted output tokens per second and CC per token for the nine named worker groups.'),
        ('saved-tip-costs', tip_chart(study), 'What a saved /btw question cost',
         'Measured resident, disk and replay charges and the first and next CPU or GPU question on each host.'),
    ]
    for name,figure,title,description in figures:
        destination = args.output / f'{name}.{args.format}'
        figure.savefig(destination,dpi=105,facecolor='white',
                       metadata={'Date':None,'Title':title,'Description':description} if args.format=='svg' else None)
        plt.close(figure)
        if args.format == 'svg':
            lines = destination.read_text().splitlines()
            destination.write_text('\n'.join(line.rstrip() for line in lines) + '\n')

if __name__=='__main__':
    main()
