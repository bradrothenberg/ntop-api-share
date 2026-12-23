"""Check edge orientation in the saved native graph, independent of the source builder."""
from pathlib import Path
import json,math,numpy as np

def check_graph(path,angles=(0,0)):
 graph=json.loads(Path(path).read_text());byid={v['id']:v for v in graph['body']};byname={v['name']:v for v in graph['body']};overrides={byname[n]['id']:math.radians(a) for n,a in zip(('Forward root twist trim','Aft root twist trim'),angles)}
 def value(v):
  if 'ref' in v:
   ident=v['ref']['id'];return overrides[ident] if ident in overrides else value(byid[ident]['contents'])
  if 'value' in v:
   q=v['value']
   if v['type']=='point':return np.array([x['val'] for x in q])
   if v['type']=='vector':return np.array([x['val'] for x in q['value']])
   return q['val']
  fn=v['func'];a=[value(x) for x in v['inputs']]
  if fn=='add<real,real>':return a[0]+a[1]
  if fn=='multiply<real,real>':return a[0]*a[1]
  if fn.startswith('rotate<spatial3d'):
   p,c,t,theta=a;t=t/np.linalg.norm(t);d=p-c;return c+d*np.cos(theta)+np.cross(t,d)*np.sin(theta)+t*np.dot(t,d)*(1-np.cos(theta))
  if fn=='core.list<point>':return np.asarray(a)
  raise ValueError(fn)
 centers=value(byname['Marine loop center rail points']['contents']);leading=value(byname['Marine loop chord and twist rail points']['contents']);profile=value(byname['Marine foil section spline points']['contents']);trailing=2*centers-leading
 assert np.linalg.norm(profile[0]-leading[0])<1e-10,'The guide must identify the actual foil nose.'
 assert np.linalg.norm(profile[len(profile)//2]-trailing[0])<1e-10,'The opposite profile point must identify the tail.'
 chord=leading-trailing;chord/=np.linalg.norm(chord,axis=1)[:,None];e=np.column_stack([-centers[:,1],centers[:,0],np.zeros(len(centers))]);e/=np.linalg.norm(e,axis=1)[:,None];score=np.sum(chord*e,axis=1)
 return {'trim_degrees':list(angles),'stations':len(score),'minimum_signed_rotation_separation':float(score.min()),'maximum_signed_rotation_separation':float(score.max()),'reversed_stations':int((score<=0).sum())}

if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('recipe');p.add_argument('--reject-reversal',action='store_true');a=p.parse_args();rows=[check_graph(a.recipe,v) for v in [(0,0),(-10,0),(10,0),(0,-10),(0,10),(-10,10),(10,-10)]];print(json.dumps(rows,indent=2))
 if a.reject_reversal:assert all(x['reversed_stations']==0 for x in rows),rows
