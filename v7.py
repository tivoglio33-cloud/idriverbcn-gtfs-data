# v7: manda TMB (va por su carril). OSM solo donde TMB se sale de la calzada, y desplazado a la derecha.
from v6 import *
import pickle
IZQ,DER=-3.5,8.5
TRAZA=[];DESC=[]
COD={f['properties']['NOM_LINIA']:f['properties']['CODI_LINIA'] for f in json.load(open(B+'web/lineas.json'))['features']};PAR={}
def paradas(nom):
    if nom not in PAR:
        try:PAR[nom]=xy([f['geometry']['coordinates'][:2][::-1] for f in json.load(open(B+f'web/parades/{COD[nom]}.json'))['features']])
        except(KeyError,FileNotFoundError):PAR[nom]=np.zeros((0,2))
    return PAR[nom]
def v7(nom,tll):
    r=unir(nom,tll);T0=xy(tll)
    if not r['rel']:return dict(linea=T0,T=T0,arreglos=[],rel=None,L=None)
    T,TH,TM,L,LH,LM=(r[k] for k in('T','TH','TM','L','LH','LM'));n=len(T);jj={}
    a=np.full(n,np.nan)
    for b in r['blo']:
        for i,j in b:
            lo,hi=max(0,j-12),min(len(L),j+13);v=T[i]-L[lo:hi];d=np.hypot(*v.T);q=lo+int(d.argmin());h=LH[q]
            s=(T[i]-L[q])@np.array([math.sin(h),-math.cos(h)]);a[i]=math.copysign(d.min(),s if abs(s)>.01 else 1);jj[i]=q
    malo=np.zeros(n,bool)
    for i in jj:malo[i]=not(IZQ<=a[i]<=DER)
    for k,b in enumerate(r['blo'][:-1]):
        if r['dec'][k]:malo[b[-1][0]:r['blo'][k+1][0][0]+1]=True
    muro=np.zeros(n,bool)
    for k,b in enumerate(r['blo'][:-1]):
        if not r['dec'][k]:muro[b[-1][0]+1:r['blo'][k+1][0][0]]=True;malo[b[-1][0]+1:r['blo'][k+1][0][0]]=False
    calle=en_calle(T,TH,4,True) # TMB clavado a otra calle: no tocar
    runs=[];i=0
    while i<n:
        if malo[i]:
            j=i
            while j+1<n and not muro[j+1] and malo[j+1:j+4].any():j+=1
            # alargar hasta donde TMB vuelve a ir normal por su carril
            x,y=i,j
            while x>0 and not muro[x-1] and TM[i]-TM[x]<45 and not(x in jj and 0<=a[x]<=5):x-=1
            while y<n-1 and not muro[y+1] and TM[y]-TM[j]<45 and not(y in jj and 0<=a[y]<=5):y+=1
            while x>0 and x not in jj:x-=1
            while y<n-1 and y not in jj:y+=1
            if runs and x<=runs[-1][1]+1:runs[-1]=(runs[-1][0],y)
            else:runs.append((x,y))
            i=max(j,y)
        i+=1
    out=[];c=0;arr=[]
    # puntos originales de TMB con su punto kilométrico
    d=[0.];q0=[T0[0]]
    for u,v in zip(T0,T0[1:]):
        if np.hypot(*(v-q0[-1]))>.3:d.append(d[-1]+np.hypot(*(v-q0[-1])));q0.append(v)
    q0=np.array(q0);d=np.array(d);pos=0.
    for x,y in runs:
        if x not in jj or y not in jj:continue
        j0,j1=jj[x],jj[y]
        if j1<=j0:continue
        lt,lo=TM[y]-TM[x],LM[j1]-LM[j0]
        if not(.6*lt-30<lo<1.5*lt+45):continue
        if calle[x:y+1].mean()>.6 :continue
        # solo si TMB se sale de verdad: >12 m a la derecha o >7 m a la izquierda del eje, o hueco sin calle
        ar=a[x:y+1];hueco=any(r['dec'][k] and x<=b[-1][0]<=y for k,b in enumerate(r['blo'][:-1]))
        if not(hueco or np.nanmax(ar)>12 or np.nanmin(ar)<-7):continue
        acort=False
        # REGLA DE ORO: nunca tapar un desvío de TMB
        if any(not r['dec'][k] and x<r['blo'][k+1][0][0] and y>b[-1][0] for k,b in enumerate(r['blo'][:-1])):continue
        s1,s2=seg(T[x:y+1],L[j0:j1+1]),seg(L[j0:j1+1],T[x:y+1])
        if not hueco and s2>18 and s1<12:continue # nosotros daríamos una vuelta que TMB no da
        if max(s1,s2)>(95 if hueco else 40):continue
        dl=LH[j0:j1+1];esq=ang(dl[3:],dl[:-3]).max()>.8 if len(dl)>6 else True
        if not hueco and lt<130 and esq and s1<17 and s2<17:continue # esquina: TMB ya dobla bien
        # criterio de Alberto: si una parada queda más cerca de TMB, se queda TMB
        X=paradas(nom)
        if len(X):
            choca=lambda x,y,j0,j1:((cKDTree(T[x:y+1]).query(X)[0]<15)&(cKDTree(T[x:y+1]).query(X)[0]<cKDTree(L[j0:j1+1]).query(X)[0]-2)).any()
            if choca(x,y,j0,j1):
                # v7b (22/12, H8 en Sant Adrià): una parada al lado no anula el arreglo
                # entero; se acorta para respetar TMB junto a la parada.
                b_=np.array([malo[q] and (q not in jj or not(IZQ-3<=a[q]<=DER+3)) for q in range(x,y+1)])
                if not b_.any():continue
                nx,ny=x+int(b_.argmax()),y-int(b_[::-1].argmax());ok_=False
                while nx<ny:
                    while nx>x and not(nx in jj and IZQ-1<=a[nx]<=DER):nx-=1
                    while ny<y and not(ny in jj and IZQ-1<=a[ny]<=DER):ny+=1
                    if nx in jj and ny in jj and jj[ny]>jj[nx] and not choca(nx,ny,jj[nx],jj[ny]):ok_=True
                    break
                if not ok_:
                    if TRAZA is not None:TRAZA.append((nom,T[(x+y)//2],round(float(max(s1,s2)),1),TM[y]-TM[x]));DESC.append(dict(nom=nom,x=x,y=y,T=T,p=T[(x+y)//2],m=round(float(lt)),sep=round(float(max(s1,s2)),1),nuevo=L[j0:j1+1]+np.c_[np.sin(LH[j0:j1+1]),-np.cos(LH[j0:j1+1])]*2.5))
                    continue
                x,y=nx,ny;j0,j1=jj[x],jj[y];lt,lo=TM[y]-TM[x],LM[j1]-LM[j0];acort=True
        d0,d1=np.clip(a[x],0,8.5 if acort else 5.5),np.clip(a[y],0,8.5 if acort else 5.5);t=(LM[j0:j1+1]-LM[j0])/max(lo,.1)
        off=d0+(d1-d0)*t
        Lp=L[j0:j1+1]+np.c_[np.sin(LH[j0:j1+1]),-np.cos(LH[j0:j1+1])]*off[:,None]
        hh=np.c_[np.cos(LH[j0:j1+1]),np.sin(LH[j0:j1+1])];G=[T[x]];gh=[hh[0]]
        for z in range(1,len(Lp)-1):
            st=Lp[z]-G[-1]
            if st@hh[z]>.3 and st@(hh[z]+gh[-1])>0:G.append(Lp[z]);gh.append(hh[z])
        while len(G)>1 and ((T[y]-G[-1])@hh[-1]<.5 or (T[y]-G[-1])@gh[-1]<-.5):G.pop();gh.pop()
        m0,m1=TM[x],TM[y];out+=[*q0[(d>=pos)&(d<m0-1)],*G,T[y]];pos=m1+1
        arr.append(dict(acort=acort,viejo=T[x:y+1],nuevo=np.array([*G,T[y]]),p=T[(x+y)//2],m=round(float(lt)),sep=round(float(seg(T[x:y+1],L[j0:j1+1])),1)))
    out+=[*q0[d>=pos]]
    return dict(linea=np.array(out),T=T,L=L,LH=LH,rel=r['rel'],arreglos=arr)
if __name__=='__main__':
    TT=json.load(open('/tmp/antes.json'));res={}
    for nom,dd in TT.items():
        for iv,v in enumerate(dd['variantes']):
            for s in('ida','vuelta'):
                if v.get(s) and len(v[s])>1:res[(nom,iv,s)]=dict(v7(nom,v[s]),head=v['headsign'])
    pickle.dump(res,open('/tmp/res8.pkl','wb'));pickle.dump(DESC,open('/tmp/desc.pkl','wb'))
    A=[(k,x) for k,r in res.items() for x in r['arreglos']];tot=sum(largo(xy(TT[k[0]]['variantes'][k[1]][k[2]])) for k in res)
    print(len(res),'recorridos',len(A),'arreglos en',len({k for k,_ in A}),'recorridos; km arreglados %.1f de %.0f'%(sum(x['m'] for _,x in A)/1000,tot/1000))
    st=[]
    for k,r in res.items():
        F=r['linea'];l=np.hypot(*np.diff(F,axis=0).T);O=xy(TT[k[0]]['variantes'][k[1]][k[2]]);st.append((largo(F)/largo(O),k))
        h=np.arctan2(*np.diff(F,axis=0)[:,::-1].T);w=ang(h[1:],h[:-1])>2.6
        O2=np.arctan2(*np.diff(O,axis=0)[:,::-1].T);w0=ang(O2[1:],O2[:-1])>2.6
        if w.sum()>w0.sum():print('pico',k,ll(F[1:-1][w][0]))
    print('siguen descartados por parada',[(n,[round(float(q),5) for q in ll(p)],m,round(float(l))) for n,p,m,l in TRAZA])
    print(min(st),max(st));print('60:',[ (k,x['m'],x['sep'],ll(x['p'])) for k,x in A if k[0]=='60'])
