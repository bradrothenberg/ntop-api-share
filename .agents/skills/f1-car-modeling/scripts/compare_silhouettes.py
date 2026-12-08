"""Fixed-coordinate silhouette IoU. No automatic alignment or per-view fitting."""
from pathlib import Path
import argparse,json,hashlib
import numpy as np
import trimesh
from PIL import Image,ImageDraw

def load(path,scale=1,transform=None):
 obj=trimesh.load(path,process=False);meshes=[]
 if isinstance(obj,trimesh.Scene):
  for node in obj.graph.nodes_geometry:
   matrix,name=obj.graph[node];m=obj.geometry[name].copy();m.apply_transform(matrix);meshes.append(m)
 else:meshes=[obj]
 m=trimesh.util.concatenate(meshes);m.apply_scale(scale)
 if transform is not None:m.apply_transform(np.asarray(transform,float))
 return m
def raster(mesh,axes,bounds,density,flip=False):
 lo,hi=bounds;size=np.ceil((hi-lo)*density).astype(int)+3
 if size.max()>16000 or np.prod(size)>80000000:raise ValueError('Projection too large; verify units or reduce --pixels-per-meter')
 image=Image.new('1',tuple(size));draw=ImageDraw.Draw(image)
 tri=mesh.triangles[:,:,axes].copy();tri[:,:,0]=(tri[:,:,0]-lo[0])*density+1;tri[:,:,1]=(hi[1]-tri[:,:,1])*density+1
 if flip:tri[:,:,0]=size[0]-1-tri[:,:,0]
 for polygon in tri:draw.polygon([tuple(p) for p in polygon],fill=1)
 return np.asarray(image,dtype=bool)
def compare(reference,candidate,out,density=800):
 out=Path(out);out.mkdir(parents=True,exist_ok=True);rows={};bounds=np.stack([np.minimum(reference.bounds[0],candidate.bounds[0]),np.maximum(reference.bounds[1],candidate.bounds[1])]);bounds[0]-=.01;bounds[1]+=.01
 for name,axes in [('plan',(0,1)),('side',(0,2)),('front',(1,2)),('rear',(1,2))]:
  bb=bounds[:,axes];a=raster(reference,axes,bb,density,name=='front');b=raster(candidate,axes,bb,density,name=='front');inter=int((a&b).sum());union=int((a|b).sum());rows[name]={'intersection_pixels':inter,'union_pixels':union,'iou_percent':100*inter/union if union else 0}
  rgb=np.full((*a.shape,3),[17,26,37],np.uint8);rgb[a&b]=[218,228,237];rgb[a&~b]=[30,132,255];rgb[b&~a]=[248,103,140];Image.fromarray(rgb).save(out/(name+'.png'))
 return rows
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('reference',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--reference-scale',type=float,default=1);p.add_argument('--candidate-scale',type=float,default=1);p.add_argument('--reference-transform',type=Path);p.add_argument('--pixels-per-meter',type=float,default=800);a=p.parse_args()
 transform=json.loads(a.reference_transform.read_text()) if a.reference_transform else None
 r=load(a.reference,a.reference_scale,transform);c=load(a.candidate,a.candidate_scale);views=compare(r,c,a.out,a.pixels_per_meter)
 report={'views':views,'method':'fixed-world-coordinate occupied-area intersection over union','reference_sha256':hashlib.sha256(a.reference.read_bytes()).hexdigest(),'candidate_sha256':hashlib.sha256(a.candidate.read_bytes()).hexdigest(),'reference_scale':a.reference_scale,'candidate_scale':a.candidate_scale,'reference_transform':transform,'pixels_per_meter':a.pixels_per_meter,'limits':['No proof of native provenance, topology, surface fairness or connectivity.','Front and rear have the same orthographic occupied projection; visible surfaces/depth require separate inspection.'],'legend':{'shared':'light gray','reference_only':'blue','candidate_only':'pink'}}
 (a.out/'comparison.json').write_text(json.dumps(report,indent=2));print(json.dumps(views,indent=2))
