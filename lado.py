import pickle,json,numpy as np
from scipy.spatial import cKDTree
from v6 import *
res=pickle.load(open('/tmp/res.pkl','rb'))
cod={f['properties']['NOM_LINIA']:f['properties']['CODI_LINIA'] for f in json.load(open(B+'web/lineas.json'))['features']}
def lat(P,L,LH,H=None):# + = a la derecha del sentido de marcha
    k=cKDTree(L);out=[]
    for i,c in enumerate(k.query_ball_point(P,30)):
        c=np.array(c,int)
        if H is not None and len(c):c=c[ang(LH[c],H[i])<.5]
        if not len(c):out.append(np.nan);continue
        v=P[i]-L[c];j=np.hypot(*v.T).argmin();h=LH[c[j]];out.append(v[j]@np.array([math.sin(h),-math.cos(h)]))
    return np.array(out)
if __name__=='__main__':
    A=[];S1=[];S2=[];s6=[]
    for k,r in res.items():
        if not r['rel']:continue
        L,LH,_=dens(r['L'],3);T,TH,_=dens(r['T'],8);a=lat(T,L,LH,TH);A.append(a)
        try:F=json.load(open(B+f'web/parades/{cod[k[0]]}.json'))['features']
        except:continue
        X=xy([f['geometry']['coordinates'][:2][::-1] for f in F if f['properties']['ID_SENTIT']==(1 if k[2]=='ida' else 2)] or [[0,0]])
        s=lat(X,L,LH);t=lat(X,T,TH);S1.append(s);S2.append(t)
        if k[0]=='60':print(k,'TMB respecto al eje',np.nanpercentile(a,[10,25,50,75,90]).round(1),'| parada al eje',np.nanmedian(s).round(1),'| parada a TMB',np.nanmedian(t).round(1))
    A=np.concatenate(A);A=A[~np.isnan(A)];S1=np.concatenate(S1);S2=np.concatenate(S2)
    print('TMB vs eje pct 1,5,10,25,50,75,90,95,99',np.percentile(A,[1,5,10,25,50,75,90,95,99]).round(1),'derecha>1m',(A>1).mean().round(2),'izq<-1m',(A<-1).mean().round(2),'|>12|',(abs(A)>12).mean().round(3))
    print('paradas al eje',np.nanpercentile(S1,[10,25,50,75,90]).round(1),'a TMB',np.nanpercentile(S2,[10,25,50,75,90]).round(1))
