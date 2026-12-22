import random
from ver import *
random.seed(4);A=[(k,x['p'],max(70,x['m']*.65),f"{x['m']}m sep{x['sep']}") for k,r in res.items() for x in r['arreglos']]
s=[];vis=[]
for q in [a for a in A if a[0][0]=='60']+random.sample(A,len(A)):
    if all(np.hypot(*(q[1]-z))>120 for z in vis):vis.append(q[1]);s.append(q)
print('sitios distintos',len(s));s.sort(key=lambda q:(q[0][0]!='46',q[0][0]!='H8',q[0][0]));hoja(s[:30],'/tmp/e.png',6);hoja(s[30:60],'/tmp/f.png',6)
