from ver import *
c=xy([[41.37515,2.14915]])[0];K=[k for k in res if k[0]=='D20'];print([(k,res[k]['head'],[(x['m'],x['sep']) for x in res[k]['arreglos']]) for k in K])
hoja([(k,c,170,res[k]['head'][:28]) for k in K],'/tmp/g.png',2)
import json
o=json.load(gzip.open('lineas.json.gz','rt'));print([(r['id'],r['name']) for r in o['rels'] if r['ref']=='D20'])
