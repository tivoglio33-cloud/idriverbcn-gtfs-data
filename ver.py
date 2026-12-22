import pickle,json,gzip,sys,numpy as np
import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
from v6 import xy,cs,B,ll,dens,en_calle,seg
from scipy.spatial import cKDTree
import os;res=pickle.load(open(os.environ.get('RES','/tmp/res.pkl'),'rb'));Q=[(h,o,xy(P)) for h,o,P in cs]
C=np.array([(q[:,0].min(),q[:,1].min(),q[:,0].max(),q[:,1].max()) for _,_,q in Q])
def panel(ax,k,c,r,t=''):
    x,y=c;I=np.where((C[:,2]>x-r)&(C[:,0]<x+r)&(C[:,3]>y-r)&(C[:,1]<y+r))[0]
    for i in I:ax.plot(*Q[i][2].T,color='#c9c4b8' if Q[i][0]!='service' else '#e6e3dc',lw=5 if 'motor' in Q[i][0] or 'trunk' in Q[i][0] else 4,zorder=1,solid_capstyle='round')
    R=res[k];ax.plot(*R['linea'].T,color='#1b8a3a',lw=2.6,zorder=3);ax.plot(*R['T'].T,'--',color='#d32f2f',lw=1.5,zorder=4)
    try:
        cod={f['properties']['NOM_LINIA']:f['properties']['CODI_LINIA'] for f in json.load(open(B+'web/lineas.json'))['features']}[k[0]]
        P=xy([f['geometry']['coordinates'][:2][::-1] for f in json.load(open(B+f'web/parades/{cod}.json'))['features'] if f['properties']['ID_SENTIT']==(1 if k[2]=='ida' else 2)]);ax.plot(*P.T,'o',color='#1565c0',ms=6,zorder=5)
    except Exception as e:pass
    ax.set_xlim(x-r,x+r);ax.set_ylim(y-r,y+r);ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([]);ax.set_title(f'{k[0]} {k[2]} v{k[1]} {t}',fontsize=10)
def hoja(L,f,cols=4):
    if not L:return
    n=(len(L)+cols-1)//cols;fig,a=plt.subplots(n,cols,figsize=(4.6*cols,4.9*n));a=np.array(a).ravel()
    for x in a[len(L):]:x.axis('off')
    for x,q in zip(a,L):panel(x,*q)
    plt.tight_layout();plt.savefig(f,dpi=70);plt.close()
if __name__=='__main__':
    H=[(k,xy([g['p']])[0],max(150,g['m']*.8),f"{g['usa']} calle={g['calle']} sep={g['sep']}") for k,r in res.items() for g in r['huecos']]
    hoja([h for h in H if h[3].startswith('OSM')],'/tmp/a.png')
    T=[h for h in H if h[3].startswith('TMB')];vis=[];s=[]
    for h in T:
        if all(np.hypot(*(h[1]-z))>150 for z in vis):vis.append(h[1]);s.append(h)
    print('huecos TMB distintos',len(s));hoja(sorted(s,key=lambda h:float(h[3].split('calle=')[1].split()[0]))[:16],'/tmp/b.png')
    # conflicto: TMB clavado a una calle y el final por otra paralela
    con=[]
    for k,r in res.items():
        if not r['rel']:continue
        T_,H_,M_=dens(r['T'],8);d=cKDTree(dens(r['linea'],4)[0]).query(T_)[0];e=en_calle(T_,H_,4)&(d>9);i=0
        while i<len(e):
            if e[i]:
                j=i
                while j+1<len(e) and e[j+1]:j+=1
                if M_[j]-M_[i]>70:con.append((round(M_[j]-M_[i]),k,T_[(i+j)//2],round(float(d[i:j+1].mean()))))
                i=j
            i+=1
    con.sort(key=lambda c:-c[0]);vis=[];s=[]
    for c in con:
        if all(np.hypot(*(c[2]-z))>150 for z in vis):vis.append(c[2]);s.append(c)
    print('conflictos paralelos',len(con),'sitios',len(s),[(c[0],c[1],c[3]) for c in s[:20]]);hoja([(c[1],c[2],max(130,c[0]*.7),f'{c[0]}m sep {c[3]}') for c in s[:16]],'/tmp/c.png')
    # paradas
    mal=[]
    cod={f['properties']['NOM_LINIA']:f['properties']['CODI_LINIA'] for f in json.load(open(B+'web/lineas.json'))['features']}
    for k,r in res.items():
        if not r['rel'] or k[0] not in cod:continue
        try:F=json.load(open(B+f'web/parades/{cod[k[0]]}.json'))['features']
        except:continue
        P=[f for f in F if f['properties']['ID_SENTIT']==(1 if k[2]=='ida' else 2)]
        if not P:continue
        X=xy([f['geometry']['coordinates'][:2][::-1] for f in P]);a=cKDTree(dens(r['T'],4)[0]).query(X)[0];b=cKDTree(dens(r['linea'],4)[0]).query(X)[0]
        mal+=[(round(float(b[i])),round(float(a[i])),k,P[i]['properties']['NOM_PARADA']) for i in range(len(P)) if a[i]<30 and b[i]>max(22,a[i]+8)]
    print('paradas peor que TMB',len(mal),sorted(mal,reverse=True)[:12])
