"""Draw the minimum-distance N15 solution in the pooled SA archive."""
import json
from pathlib import Path
from model import Model
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':12,'axes.labelsize':12,'legend.fontsize':12.5})
from matplotlib.patches import Polygon,Circle

def main():
    m=Model.load('datasets/N15.json'); f=json.loads(Path('results/fronts.json').read_text())['15']['methods']['SA']['pooled']; s=min(f,key=lambda s:s['objectives'][0]); fig,ax=plt.subplots(figsize=(6.3,4.4))
    for i,p in enumerate(m.polygons): ax.add_patch(Polygon(p,facecolor='#e57373',edgecolor='#a32323',alpha=.5,label='No-fly' if i==0 else None))
    for i,z in enumerate(m.data['sensitive']): ax.add_patch(Circle(z['center'],z['radius'],facecolor='#f4c55a',edgecolor='#d59b16',alpha=.22,label='Zona sensible' if i==0 else None))
    for a,b in zip(s['route'],s['route'][1:]):
        pts=m.paths[a][b]; ax.plot(*zip(*pts),color='#235c88',lw=1.5)
    for i,p in enumerate(m.points):
        marker='*' if i==0 else 's' if i in m.stations else 'o'; c='#222222' if i==0 else '#1a8358' if i in s['charges'] else '#235c88'; ax.scatter(*p,marker=marker,s=110 if i==0 else 35,color=c,zorder=3); ax.annotate(str(s['route'].index(i)),p,xytext=(4,4),textcoords='offset points',fontsize=12.5)
    ax.scatter([],[],marker='s',color='#1a8358',label='Recarga usada'); ax.scatter([],[],marker='s',color='#235c88',label='Estación'); ax.scatter([],[],marker='o',color='#235c88',label='Entrega'); ax.scatter([],[],marker='*',color='#222222',label='Hub'); ax.set(xlim=(0,100),ylim=(0,100),xlabel='x (u.d.)',ylabel='y (u.d.)',aspect='equal'); ax.legend(loc='upper left',bbox_to_anchor=(1,1),fontsize=12.5); fig.tight_layout(); fig.savefig('results/route_N15.png',dpi=180); plt.close(fig)
if __name__=='__main__': main()
