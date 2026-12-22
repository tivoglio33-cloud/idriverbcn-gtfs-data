import pickle,json,datetime,numpy as np
from scipy.spatial import cKDTree
from v6 import B,ll,xy,dens,largo
res=pickle.load(open('/tmp/res7.pkl','rb'));TT=json.load(open(B+'routes_shapes.gtfsdata'))
cod={f['properties']['NOM_LINIA']:f['properties']['CODI_LINIA'] for f in json.load(open(B+'web/lineas.json'))['features']};O={}
def simp(F,tol=.5):
    keep=np.zeros(len(F),bool);keep[[0,-1]]=1;st=[(0,len(F)-1)]
    while st:
        a,b=st.pop()
        if b-a<2:continue
        d=F[b]-F[a];l=np.hypot(*d);v=F[a+1:b]-F[a]
        if l<1e-6:e=np.hypot(*v.T)
        else:t=np.clip(v@d/l/l,0,1);e=np.hypot(*(v-t[:,None]*d).T)
        m=int(e.argmax())
        if e[m]>tol:keep[a+1+m]=1;st+=[(a,a+1+m),(a+1+m,b)]
    return F[keep]
for (n,iv,s),r in res.items():
    F=r['linea'];F=simp(F[[0]+[i for i in range(1,len(F)) if np.hypot(*(F[i]-F[i-1]))>.5]]);t=TT[n]['variantes'][iv][s];P=[]
    try:
        T=cKDTree(dens(xy(t),4)[0])
        for f in json.load(open(B+f'web/parades/{cod[n]}.json'))['features']:
            c=f['geometry']['coordinates']
            if f['properties']['ID_SENTIT']==(1 if s=='ida' else 2) and T.query(xy([c[:2][::-1]]))[0][0]<30:P.append([c[1],c[0],f['properties']['CODI_PARADA'],f['properties']['NOM_PARADA']])
    except (KeyError,FileNotFoundError):pass
    O.setdefault(n,[]).append(dict(headsign=r['head'],sentido=s,tmb=[[float(a),float(b)] for a,b in t],pegado=[[float(x) for x in ll(p)] for p in F],ok=True,ratio=round(largo(F)/max(1,largo(xy(t))),3),paradas=P,conParadas=True,arreglos=[dict(m=a['m'],p=[float(q) for q in ll(a['p'])]) for a in r['arreglos']]))
import re
orden=sorted(O,key=lambda n:(0,int(n),'') if n.isdigit() else (1,int(re.sub(r'\D','',n) or 0),re.sub(r'\d','',n)))
orden=sorted(orden,key=lambda n:(not n.isdigit(),re.sub(r'\d','',n),int(re.sub(r'\D','',n) or 0)))
json.dump(dict(fecha=datetime.datetime.now(datetime.timezone.utc).isoformat(),version=7,lineas={n:O[n] for n in orden}),open(B+'prueba/pegados.json','w'),ensure_ascii=False,separators=(',',':'))
x=sorted((i['ratio'],n,i['sentido']) for n,l in O.items() for i in l);print('largo pegado/TMB',x[:4],x[-6:])
