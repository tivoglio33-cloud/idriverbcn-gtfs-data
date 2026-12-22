import os;os.environ['RES']='/tmp/res7.pkl'
from ver import *
from v6 import unir,seg,ang
import math
F=json.load(open(B+'routes_shapes.gtfsdata'))
from lado import lat
for s in('ida','vuelta'):
    r=unir('H8',xy(json.load(open('/tmp/antes.json'))['H8']['variantes'][0][s]).tolist() and json.load(open('/tmp/antes.json'))['H8']['variantes'][0][s])
    T,TH,_=dens(xy(F['H8']['variantes'][0][s]),8);a=lat(T,r['L'],r['LH'],None);i=0
    M=dens(xy(F['H8']['variantes'][0][s]),8)[2]
    while i<len(a):
        if not(-3.5<=a[i]<=8.5):
            j=i
            while j+1<len(a) and not(-3.5<=a[j+1]<=8.5):j+=1
            p=ll(T[(i+j)//2])
            print(s,round(M[j]-M[i]),'m',np.nanmin(a[i:j+1]).round(1) if not np.isnan(a[i:j+1]).all() else 'nan',np.nanmax(a[i:j+1]).round(1) if not np.isnan(a[i:j+1]).all() else '',[float(q) for q in p]);i=j
        i+=1
R=res
fig,ax=plt.subplots(1,2,figsize=(15,8))
for x,s in zip(ax,('ida','vuelta')):
    res[('H8',0,s)]=dict(R[('H8',0,s)],linea=xy(F['H8']['variantes'][0][s]))
    panel(x,('H8',0,s),xy([[41.4335,2.1975]])[0],480,'zona Sant Adria')
plt.tight_layout();plt.savefig('/tmp/h8.png',dpi=80)
