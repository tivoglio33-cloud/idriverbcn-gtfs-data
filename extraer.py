# Saca de OpenStreetMap las líneas de bus (relaciones) y las calles de la zona
import osmium, json, gzip, sys
S,W,N,E=41.25,1.95,41.55,2.35
HW={'motorway','motorway_link','trunk','trunk_link','primary','primary_link','secondary','secondary_link','tertiary','tertiary_link','unclassified','residential','living_street','service','busway','pedestrian','road'}
rels=[];need=set()
cnt={'rel':0,'route':0,'bus':0}
from collections import Counter
nets=Counter()
class R(osmium.SimpleHandler):
    def relation(self,r):
        cnt['rel']+=1
        g=lambda k:r.tags.get(k) or ''
        if g('type')!='route':return
        cnt['route']+=1
        if g('route') not in('bus','minibus'):return
        cnt['bus']+=1
        nets[(g('network'),g('operator'))]+=1
        nt=(g('network')+' '+g('operator')).lower()
        if not('tmb' in nt or 'transports metropolitans de barcelona' in nt or 'transports de barcelona' in nt):return
        m=[(x.ref,x.role) for x in r.members if x.type=='w']
        rels.append({'id':r.id,'ref':g('ref'),'name':g('name'),'m':m})
        need.update(x for x,_ in m)
R().apply_file(sys.argv[1])
ways={};calles=[]
class G(osmium.SimpleHandler):
    def way(self,w):
        hw=w.tags.get('highway');n=w.id in need
        if not n and hw not in HW:return
        try:c=[[round(x.location.lat,6),round(x.location.lon,6),x.ref] for x in w.nodes]
        except osmium.InvalidLocationError:return
        if n:ways[w.id]=c
        if hw in HW and any(S<p[0]<N and W<p[1]<E for p in c):
            o=w.tags.get('oneway','');o=1 if o in('yes','1','true') or w.tags.get('junction')=='roundabout' or hw=='motorway' else(-1 if o=='-1' else 0)
            calles.append([hw,o,[p[:2] for p in c]])
G().apply_file(sys.argv[1],locations=True)
json.dump({'rels':rels,'ways':ways},gzip.open('lineas.json.gz','wt'))
json.dump(calles,gzip.open('calles.json.gz','wt'))
print(len(rels),'relaciones',len(ways),'tramos',len(calles),'calles')

open('log.txt','w').write(repr(cnt)+'\n'+'\n'.join(map(repr,nets.most_common(40)))+f'\n{len(rels)} {len(ways)} {len(calles)}')
