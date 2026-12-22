# Arreglo a mano de un trozo: python manual -> añade a arreglos.json (sitio 52: H8/H4 ida en Sant Adrià)
import re,sys
from v6 import *
from lado import lat
src=open('genera_parches.py').read();ns={'np':np,'dens':dens,'largo':largo};exec(src[src.index('def suave'):src.index('SUAVE=')],ns)
e=open('exporta.py').read();exec(e[e.index('def simp'):e.index('for (n,iv,s)')],ns)
TT=json.load(open('/tmp/antes.json'));AR=[a for a in json.load(open('arreglos/arreglos.json')) if a['num']!=52]
O=xy([[41.4350,2.1938]])[0]
for nom in('H8','H4'):
    for v in TT[nom]['variantes']:
        r=unir(nom,v['ida']);T,TH,TM=dens(xy(v['ida']),4);L,LH,LM=r['L'],r['LH'],r['LM'];d=np.hypot(*(T-O).T);c=int(d.argmin())
        dn=cKDTree(L).query(T)[0]
        x=c
        while dn[x]>4 or d[x]<60:x-=1
        x=int(np.abs(TM-(TM[x]-45)).argmin())
        y=int(np.abs(TM-TM[c]-108).argmin())
        A=lat(T,L,LH,TH);j0=int(np.hypot(*(L-T[x]).T).argmin());j1=j0+int(np.hypot(*(L[j0:j0+120]-T[y]).T).argmin())
        s_=LM[j0:j1+1]-LM[j0];tot=s_[-1];o0,o1=float(np.clip(A[x],0,4)),float(A[y])
        off=np.interp(s_,[0,25,tot-45,tot],[o0,2.2,2.2,o1]);h=LH[j0:j1+1]
        N=L[j0:j1+1]+np.c_[np.sin(h),-np.cos(h)]*off[:,None];N=np.vstack([T[x],N[1:-1],T[y]])
        N=ns['suave'](N,T[x-8:x],T[y+1:y+9],0,14)
        V=[[float(z) for z in ll(p)] for p in ns['simp'](T[x:y+1],.3)];W=[[float(z) for z in ll(p)] for p in ns['simp'](N,.4)]
        q=dict(num=52,linea=nom,sentido='ida',viejo=V,nuevo=W)
        if not any(b['num']==52 and b['linea']==nom for b in AR):AR.append(q)
        print(nom,'offset final',round(o1,1),'largo',round(float(TM[y]-TM[x])),'->',round(largo(N)))
json.dump(AR,open('arreglos/arreglos.json','w'),separators=(',',':'));print(len(AR),'arreglos')
