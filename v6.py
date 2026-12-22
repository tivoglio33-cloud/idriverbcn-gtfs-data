import json,gzip,math,sys
import numpy as np
from scipy.spatial import cKDTree
B='/home/claude/idriverbcn-gtfs-data/'
KY=111195.;KX=KY*math.cos(math.radians(41.39))
xy=lambda P:np.array([[ (p[1]-2.15)*KX,(p[0]-41.39)*KY] for p in P],float)
ll=lambda p:[round(p[1]/KY+41.39,6),round(p[0]/KX+2.15,6)]
def dens(P,step):
    keep=[0]+[i for i in range(1,len(P)) if np.hypot(*(P[i]-P[i-1]))>.3]
    P=P[keep];d=np.hypot(*np.diff(P,axis=0).T);out=[];hd=[];m=[];acc=0
    for i,l in enumerate(d):
        n=max(1,int(math.ceil(l/step)));h=math.atan2(P[i+1][1]-P[i][1],P[i+1][0]-P[i][0])
        for k in range(n):out.append(P[i]+(P[i+1]-P[i])*k/n);hd.append(h);m.append(acc+l*k/n)
        acc+=l
    out.append(P[-1]);hd.append(hd[-1]);m.append(acc)
    return np.array(out),np.array(hd),np.array(m)
ang=lambda a,b:np.abs((a-b+np.pi)%(2*np.pi)-np.pi)
# --- calles
cs=json.load(gzip.open('calles.json.gz','rt'));SP=[];SH=[]
for hw,o,P in cs:
    if hw in('service','pedestrian') and False:continue
    q=xy(P)
    if len(q)<2 or np.hypot(*(q[-1]-q[0]))+len(q)<1:continue
    a,h,_=dens(q,8) if np.hypot(*np.diff(q,axis=0).T).max()>.3 else (None,None,None)
    if a is None:continue
    if o>=0:SP.append(a);SH.append(h)
    if o<=0:SP.append(a);SH.append(h+np.pi)
SP=np.vstack(SP);SH=np.concatenate(SH);KS=cKDTree(SP)
def en_calle(P,H,r=9,dos=False):
    res=np.zeros(len(P),bool)
    for i,c in enumerate(KS.query_ball_point(P,r+3)):
        if c:
            c=np.array(c);ok=(ang(SH[c],H[i])<.6)|(dos&(ang(SH[c],H[i]+np.pi)<.6))
            if ok.any():
                v=SP[c][ok]-P[i];n=np.array([-math.sin(H[i]),math.cos(H[i])]);res[i]=np.abs(v@n).min()<r
    return res
# --- líneas de OSM
o=json.load(gzip.open('lineas.json.gz','rt'));W=o['ways'];REL={}
for r in o['rels']:
    ws=[W[str(i)] for i,ro in r['m'] if str(i) in W and not('platform' in ro or 'stop' in ro)]
    ws=[w for w in ws if len(w)>1]
    L=[];last=None;g=0
    for i,w in enumerate(ws):
        n=list(w);nx=ws[i+1] if i+1<len(ws) else None;ids=[p[2] for p in n];cl=ids[0]==ids[-1] and len(n)>3
        if last is None:
            if nx and not cl and ids[0] in [p[2] for p in nx]:n.reverse()
        elif cl:
            if last in ids:k=ids.index(last);n=n[k:]+n[1:k+1]
            else:g+=1
        elif ids[-1]==last:n.reverse()
        elif ids[0]!=last:g+=1
        if cl and nx:
            nd={p[2] for p in (nx if nx[0][2]==nx[-1][2] else (nx[0],nx[-1]))}
            for k in range(1,len(n)):
                if n[k][2] in nd:n=n[:k+1];break
        last=n[-1][2];L+=n
    if len(L)>5:REL.setdefault(r['ref'].strip().upper(),[]).append((r['id'],r['name'],g,xy(L)))
def casar(T,TH,L,LH,R=25):
    k=cKDTree(L);N=len(L)+1;bit=np.zeros(N+1);arg=-np.ones(N+1,int);par=[];node=[]
    best=(0,-1)
    for i,c in enumerate(k.query_ball_point(T,R)):
        if not c:continue
        c=np.array(sorted(c));c=c[ang(LH[c],TH[i])<.9]
        if not len(c):continue
        d=np.hypot(*(L[c]-T[i]).T);up=[]
        for j,dj in zip(c,d):
            x=j+1;v=0;a=-1
            while x>0:
                if bit[x]>v:v=bit[x];a=arg[x]
                x-=x&-x
            up.append((v+1-dj/40,j,a))
        for v,j,a in up:
            node.append((i,j));par.append(a);q=len(node)-1;x=j+1
            while x<=N:
                if v>bit[x]:bit[x]=v;arg[x]=q
                x+=x&-x
            if v>best[0]:best=(v,q)
    p=[];q=best[1]
    while q>=0:p.append(node[q]);q=par[q]
    return p[::-1]
def largo(P):return float(np.hypot(*np.diff(P,axis=0).T).sum()) if len(P)>1 else 0
def seg(P,Q): # máx distancia de P a Q
    return float(cKDTree(Q).query(P)[0].max()) if len(P) and len(Q) else 0
def unir(nom,tll):
    T0=xy(tll);T,TH,TM=dens(T0,8);best=None
    for rid,name,g,Lx in REL.get(nom.upper(),[]):
        L,LH,LM=dens(Lx,4);p=casar(T,TH,L,LH)
        if best is None or len(p)>len(best[0]):best=(p,rid,name,g,L,LH,LM)
    if not best or len(best[0])<.4*len(T):return dict(linea=T0,osm=0,rel=None,huecos=[],T=T)
    p,rid,name,g,L,LH,LM=best;n=len(T)
    # regla de oro: TMB clavado a una calle y OSM por otra paralela -> manda TMB
    clav=en_calle(T,TH,4);dd={i:float(np.hypot(*(L[j]-T[i]))) for i,j in p};con=np.array([clav[i] and dd.get(i,0)>9 for i in range(n)]);quita=set();i=0;par=0
    while i<n:
        if con[i]:
            j=i
            while j+1<n and con[j+1]:j+=1
            if TM[j]-TM[i]>70:quita|=set(range(i,j+1));par+=1
            i=j
        i+=1
    p=[q for q in p if q[0] not in quita]
    D={i:float(np.hypot(*(L[j]-T[i]))) for i,j in p}
    calle=en_calle(T,TH,9,True);out=[];hue=[];mos=0
    # tramos continuos casados
    blo=[[p[0]]]
    for a,b in zip(p,p[1:]):
        if (TM[b[0]]-TM[a[0]]>40) or (LM[b[1]]-LM[a[1]]>TM[b[0]]-TM[a[0]]+40):blo.append([b])
        else:blo[-1].append(b)
    blo=[b for b in blo if TM[b[-1][0]]-TM[b[0][0]]>30]
    if not blo:return dict(linea=T0,osm=0,rel=None,huecos=[],T=T)
    # decidir cada hueco
    dec=[]
    for a,b in zip(blo,blo[1:]):
        i0,j0=a[-1];i1,j1=b[0];tp=T[i0:i1+1];lp=L[j0:j1+1];lt=TM[i1]-TM[i0];lo=LM[j1]-LM[j0]
        c=float(calle[i0:i1+1].mean());sep=max(seg(tp,lp),seg(lp,tp))
        ok=c<.5 and not(set(range(i0,i1+1))&quita) and sep<95 and .7*lt-30<lo<1.45*lt+40
        dec.append(ok);hue.append(dict(m=round(lt),osm=round(lo),calle=round(c,2),sep=round(sep),usa='OSM' if ok else 'TMB',p=ll(T[(i0+i1)//2])))
    J=lambda b:b
    def corte(b,fin): # punto de empalme donde los dos casi se tocan
        r=b[::-1] if fin else b;m=min(r[:40],key=lambda q:D[q[0]]);
        for q in r[:40]:
            if D[q[0]]<4:return q
        return m
    i,j=corte(blo[0],False);out+=[*T[:i]] ;cj=j;
    for k,b in enumerate(blo):
        if k==len(blo)-1:
            i,j2=corte(b,True);out+=[*L[cj:j2+1]];mos+=LM[j2]-LM[cj];out+=[*T[i+1:]]
        elif dec[k]:
            pass
        else:
            i,j2=corte(b,True);i2,j3=corte(blo[k+1],False)
            if j2>=cj:out+=[*L[cj:j2+1]];mos+=LM[j2]-LM[cj]
            out+=[*T[i+1:i2]];cj=j3
    F=np.array(out);return dict(linea=F,osm=mos/largo(F),rel=rid,name=name,g=g,huecos=hue,T=T,L=L,p=p,blo=blo,dec=dec,LH=LH,LM=LM,TM=TM,TH=TH,ini=TM[blo[0][0][0]],fin=TM[-1]-TM[blo[-1][-1][0]])
if __name__=='__main__':
    TT=json.load(open(B+'routes_shapes.gtfsdata'));tot=0;res={};mo=mt=0
    for nom,d in TT.items():
        for iv,v in enumerate(d['variantes']):
            for s in('ida','vuelta'):
                if not v.get(s) or len(v[s])<2:continue
                r=unir(nom,v[s]);res[(nom,iv,s)]=r;r['head']=v['headsign']
                F=r['linea'];l=largo(F);mt+=l;mo+=r['osm']*l
                r['c_tmb']=float(en_calle(*dens(xy(v[s]),8)[:2],5).mean());r['c_fin']=float(en_calle(*dens(F,8)[:2],5).mean())
                r['salto']=float(np.hypot(*np.diff(F,axis=0).T).max()) if r['rel'] else 0
                dF=dens(F,8)[0];r['fuera']=seg(dF,dens(xy(v[s]),8)[0])
    import pickle;pickle.dump(res,open('/tmp/res.pkl','wb'))
    x=[r['osm'] for r in res.values()]
    print(len(res),'recorridos; con dibujo OSM',sum(a>0 for a in x),'; >=95%:',sum(a>=.95 for a in x),'; 80-95:',sum(.8<=a<.95 for a in x),'; 1-80:',sum(0<a<.8 for a in x),'; nada:',sum(a==0 for a in x));print('km OSM %.0f de %.0f'%(mo/1000,mt/1000))
    print('en calle (5 m) TMB %.3f -> final %.3f'%(np.mean([r['c_tmb'] for r in res.values()]),np.mean([r['c_fin'] for r in res.values()])))
    h=[(k,g) for k,r in res.items() for g in r['huecos']];print('huecos',len(h),'usa OSM',sum(g['usa']=='OSM' for _,g in h))
    print('sin OSM:',sorted({k[0] for k,r in res.items() if not r['osm']}))
    print('peores saltos',sorted([(round(r['salto']),k) for k,r in res.items()],reverse=True)[:8]);print('más lejos de TMB',sorted([(round(r['fuera']),k) for k,r in res.items()],reverse=True)[:15])
    for k in[('46',0,'ida'),('46',0,'vuelta'),('H8',0,'ida'),('H8',0,'vuelta'),('7',0,'ida')]:r=res[k];print(k,round(r['osm'],3),r['g'],round(r['c_tmb'],2),round(r['c_fin'],2),r['huecos'],round(r['ini']),round(r['fin']))
