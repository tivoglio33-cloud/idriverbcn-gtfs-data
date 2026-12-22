import pickle,json,re,numpy as np
from v6 import B,ll,largo
src=open('exporta.py').read();ns={'np':np};exec(src[src.index('def simp'):src.index('for (n,iv,s)')],ns);simp=ns['simp']
res=pickle.load(open('/tmp/res7.pkl','rb'));ap=json.load(open('aprobados.json'));out=[];ya=set()
from v6 import dens
def suave(P,ant,sig,des,sg):
    # suaviza el trozo nuevo (con un poco de TMB a cada lado para que el empalme no haga pico)
    Q=dens(np.vstack([ant,P,sig]),2)[0];m0=largo(ant)+np.hypot(*(P[0]-ant[-1]));k=int(3*sg/2);w=np.exp(-.5*(np.arange(-k,k+1)*2/sg)**2);w/=w.sum()
    R=np.c_[tuple(np.convolve(np.pad(Q[:,c],k,mode='edge'),w,'valid') for c in(0,1))]
    a=int(np.hypot(*(R-P[0]).T).argmin());b=len(R)-1-int(np.hypot(*(R[::-1]-P[-1]).T).argmin())
    return np.vstack([P[0],R[a+2:b-1],P[-1]])
SUAVE={(18,'96','vuelta'):14,(18,'137','ida'):14,(18,'138','vuelta'):14,(18,'96','ida'):14,(7,'27','ida'):12,(7,'D40','ida'):12,(32,'133','vuelta'):8,(32,'H4','vuelta'):0}
for (n,iv,s),r in res.items():
    for x in r['arreglos']:
        q=ll(x['p']);a=next((a for a in ap if ((q[1]-a['p'][1])*.75)**2+(q[0]-a['p'][0])**2<.0009**2),None)
        if not a:continue
        sg=SUAVE.get((a['num'],n,s),0)
        if sg:
            T=r['T'];i=int(np.hypot(*(T-x['viejo'][0]).T).argmin());j=i+len(x['viejo'])-1;N=suave(x['nuevo'],T[max(0,i-5):i],T[j+1:j+6],0,sg)
            from scipy.spatial import cKDTree
            print(a['num'],n,s,'se mueve como mucho',round(float(cKDTree(dens(x['nuevo'],1)[0]).query(N)[0].max()),1),'m');x=dict(x,nuevo=N)
        v=[[float(z) for z in ll(p)] for p in simp(x['viejo'],.3)];w=[[float(z) for z in ll(p)] for p in simp(x['nuevo'],.4)]
        k=(n,s,json.dumps(v[0]),json.dumps(v[-1]))
        if k in ya:continue
        ya.add(k);out.append(dict(num=a['num'],linea=n,sentido=s,viejo=v,nuevo=w))
json.dump(out,open('arreglos/arreglos.json','w'),separators=(',',':'));print(len(out),'parches',sorted({o['num'] for o in out}))
