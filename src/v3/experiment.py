"""Two small differentiable renderers for a single calibrated character."""
import argparse
import json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import cKDTree
import torch
import trimesh

ROOT=Path(__file__).resolve().parents[2]
INPUT=ROOT/'build/v3'
OUT=INPUT/'fit'
OUT.mkdir(exist_ok=True)
NAMES=['front','left','back','high']
W,H=96,168
OFFSET=np.array([40,40,0])
SHAPE=(81,81,152)
C=np.array([48.,83.5])
DEVICE='cuda'


def tensor(x,dtype=torch.float32):
    return torch.as_tensor(x,device=DEVICE,dtype=dtype)


def camera(az,el):
    a,e=np.deg2rad([az,el])
    s,c=np.sin(a),np.cos(a)
    return np.array([[c,s,0],[s*np.sin(e),-c*np.sin(e),-np.cos(e)],
                     [s*np.cos(e),-c*np.cos(e),np.sin(e)]]).round(8)


def foreground(name):
    data=np.asarray(Image.open(INPUT/f'views/{name}.png')).astype('f')/255
    data[:,:,:3]*=data[:,:,3:]
    yy,xx=np.where(data[:,:,3])
    return data,[xx.min(),yy.min(),xx.max(),yy.max()]


def target(image,bounds,scale,shift):
    x1,y1,x2,y2=bounds
    center=np.array([(x1+x2)/2,(y1+y2)/2])
    # Low-pass the foreground and mask together before sampling.
    src=nd.gaussian_filter(image,(scale*.38,scale*.38,0))
    xy=(np.indices((H,W))[::-1].transpose(1,2,0)-C)*scale+center+shift
    return np.stack([nd.map_coordinates(channel,xy[:,:,::-1].transpose(2,0,1),order=1)
                     for channel in src.transpose(2,0,1)],axis=-1)


def calibrate(xyz):
    # Fit orthographic views using silhouettes only. Grid pixels are one cell wide.
    configs=[]
    targets=[]
    for name,az,el in zip(NAMES,[0,90,180,40],[0,0,0,36]):
        img,b=foreground(name)
        angles=[(az,el)] if name!='high' else [(a,e) for a in range(28,57,4) for e in range(22,55,4)]
        best=None
        for a,e in angles:
            mat=camera(a,e)
            proj=(xyz-[0,0,75.5])@mat.T
            pix=np.rint(proj[:,:2]+C).astype(int)
            mask=np.zeros((H,W),bool)
            mask[pix[:,1],pix[:,0]]=True
            y,x=np.where(mask)
            mid=np.array([(x.min()+x.max())/2,(y.min()+y.max())/2])
            scale=(b[3]-b[1]+1)/(y.max()-y.min()+1)
            yy,xx=np.indices((H,W))
            px=np.rint((xx-mid[0])*scale+(b[0]+b[2])/2).astype(int)
            py=np.rint((yy-mid[1])*scale+(b[1]+b[3])/2).astype(int)
            ref=img[py.clip(0,len(img)-1),px.clip(0,img.shape[1]-1),3]>.5
            ref &= (px>=0)&(px<img.shape[1])&(py>=0)&(py<len(img))
            for dx in range(-3,4):
                for dy in range(-2,3):
                    moved=np.roll(ref,(dy,dx),axis=(0,1))
                    score=np.sum(mask&moved)/np.sum(mask|moved)
                    if best is None or score>best[0]:
                        best=score,a,e,scale,(C-mid-[dx,dy])*scale
        score,a,e,scale,shift=best
        print(name,a,e,scale,shift,score,flush=True)
        configs.append(dict(view=name,az=a,el=e,scale=float(scale),shift=shift.tolist()))
        targets.append(target(img,b,scale,shift).reshape(-1,4))
    (OUT/'cameras.json').write_text(json.dumps(configs,indent=2))
    return [camera(item['az'],item['el']) for item in configs],np.stack(targets)


def index_grid(grid,p):
    return grid[tuple((p+OFFSET).T)]


def project(p,mat):
    return (p-[0,0,75.5])@mat.T+[*C,0]


def voxel_rays(p,mat):
    # Ray-box slab intersection. One sample per intersected voxel.
    q=project(p,mat)
    ij=np.rint(q[:,:2]).astype(int)
    if np.count_nonzero(mat[2])==1:
        return ij[:,0]+W*ij[:,1],np.arange(len(p)),q[:,2]
    pix=[]; ids=[]; depth=[]
    for dx in (-1,0,1):
        for dy in (-1,0,1):
            xy=ij+[dx,dy]
            rel=(xy-q[:,:2])@mat[:2]
            t1=(-.5-rel)/mat[2]
            t2=(.5-rel)/mat[2]
            lo=np.minimum(t1,t2).max(1)
            hi=np.maximum(t1,t2).min(1)
            ok=(lo<hi-1e-6)&(xy[:,0]>=0)&(xy[:,0]<W)&(xy[:,1]>=0)&(xy[:,1]<H)
            pix.append(xy[ok,0]+W*xy[ok,1])
            ids.append(np.flatnonzero(ok))
            depth.append(q[ok,2]+hi[ok])
    return tuple(map(np.concatenate,(pix,ids,depth)))


def packed(pixel,idx,depth,limit):
    # Depth sort and truncate only the back of each ray.
    order=np.lexsort((-depth,pixel))
    pixel=pixel[order]
    unique,start,count=np.unique(pixel,return_index=True,return_counts=True)
    n=min(limit,count.max())
    rank=np.arange(len(pixel))-np.repeat(start,count)
    ray=np.full((len(unique),n),-1,dtype=np.int32)
    valid=rank<n
    ray[np.repeat(np.arange(len(unique)),count)[valid],rank[valid]]=idx[order[valid]]
    return tensor(unique,torch.long),tensor(ray,torch.long)


def composite(alpha,rgb):
    transmission=torch.cumprod(1-alpha,1)
    w=alpha*torch.cat([torch.ones_like(alpha[:,:1]),transmission[:,:-1]],1)
    return torch.cat([(w[:,:,None]*rgb).sum(1),1-transmission[:,-1:]],1)


def initial_colors(points,surface,mats,refs):
    # Choose a near-facing visible colour. Fill hidden surfaces by proximity.
    total=np.zeros((len(points),3))
    weights=np.zeros(len(points))
    for i,m in enumerate(mats):
        p=project(points,m)
        pix=np.rint(p[:,0]).astype(int)+W*np.rint(p[:,1]).astype(int)
        zbuf=np.full(H*W,-999.)
        np.maximum.at(zbuf,pix[surface],p[surface,2])
        rgba=refs[i,pix]
        weight=np.exp(-np.maximum(0,zbuf[pix]-p[:,2])**2/2)*(rgba[:,3]>.55)
        weight*=.35 if i==3 else 1.
        total+=weight[:,None]*rgba[:,:3]/np.maximum(rgba[:,3:],.01)
        weights+=weight
    valid=surface&(weights>.1)
    rgb=total/np.maximum(.01,weights[:,None])
    rgb[~valid]=rgb[valid][cKDTree(points[valid]).query(points[~valid])[1]]
    return rgb.clip(.03,.97)


def fit_loss(pred,ref):
    return (pred[:,:3]-ref[:,:3]).abs().mean()+.8*(pred[:,3]-ref[:,3]).square().mean()


def adjacent(points):
    ids=np.full(SHAPE,-1,int)
    ids[tuple((points+OFFSET).T)]=np.arange(len(points))
    edges=[]
    for k in range(3):
        a,b=np.moveaxis(ids,k,0)[:-1],np.moveaxis(ids,k,0)[1:]
        ok=(a>=0)&(b>=0)
        edges.append(np.stack((a[ok],b[ok])))
    return tensor(np.concatenate(edges,axis=1),torch.long)


def voxels(points,inside,rgb,mats,refs,steps):
    rays=[packed(*voxel_rays(points,m),100) for m in mats]
    a,b=adjacent(points)
    prior=tensor(inside)
    logits=torch.nn.Parameter(prior*8-5)
    color=torch.nn.Parameter(torch.logit(tensor(rgb)))
    opt=torch.optim.Adam([dict(params=[logits],lr=.24),dict(params=[color],lr=.12)])
    for step in range(steps):
        opt.zero_grad()
        density=logits.sigmoid()
        col=color.sigmoid()
        loss=0
        for (pixel,idx),ref in zip(rays,refs):
            pred=composite(density[idx]*(idx>=0),col[idx])
            loss=loss+fit_loss(pred,ref[pixel])/len(mats)
        reg=.045*(density-prior).abs().mean()+.065*(density[a]-density[b]).abs().mean()
        reg+=.012*(col[a]-col[b]).abs().mean()+.03*(density*(1-density)).mean()
        (loss+reg).backward()
        opt.step()
        if step%30==0 or step==steps-1:
            print('voxels',step,float(loss.detach()),flush=True)
    prob=logits.detach().sigmoid().cpu().numpy()
    out=color.detach().sigmoid().cpu().numpy()
    np.savez_compressed(OUT/'probability.npz',xyz=points,p=prob,rgb=out)
    return prob>=.5,out


def gaussian_rays(center,mat):
    p=project(center,mat)
    # Rebuild local 5x5 support and front-to-back order periodically.
    offsets=np.indices((5,5)).reshape(2,-1).T-2
    xy=np.rint(p[:,:2]).astype(int)[:,None]+offsets
    pixel=(xy[:,:,0]+W*xy[:,:,1]).ravel()
    idx=np.repeat(np.arange(len(center)),25)
    ok=(pixel>=0)&(pixel<W*H)
    pixels,indices=packed(pixel[ok],idx[ok],p[idx[ok],2],160)
    grid=torch.stack((pixels%W,pixels//W),1)
    return pixels,indices,grid,tensor(mat[:2])


def gaussians(seed,points,rgb,mats,refs,steps,grid):
    mesh=trimesh.Trimesh(seed['vertices'],seed['faces'],process=False)
    start,_=trimesh.sample.sample_surface(mesh,28000,seed=17)
    base=tensor(start)
    offset=torch.nn.Parameter(torch.zeros_like(base))
    scale=torch.nn.Parameter(torch.zeros_like(base[:,0]))
    logit=torch.nn.Parameter(torch.full_like(scale,1.2))
    prior_rgb=rgb[cKDTree(points).query(start)[1]]
    colors=torch.nn.Parameter(torch.logit(tensor(prior_rgb)))
    a=tensor(cKDTree(start).query(start,k=6)[1][:,1:],torch.long)
    opt=torch.optim.Adam([dict(params=[offset],lr=.066),dict(params=[scale,logit],lr=.09),
                           dict(params=[colors],lr=.12)])
    origin=tensor([0,0,75.5])
    principal=tensor(C)
    for step in range(steps):
        opt.zero_grad()
        shift=2.8*torch.tanh(offset)
        centers=base+shift
        sigma=.26+.60*scale.sigmoid()
        alpha=logit.sigmoid()
        col=colors.sigmoid()
        if step%12==0:
            rays=[gaussian_rays(centers.detach().cpu().numpy(),m) for m in mats]
        loss=0.
        for (pixel,idx,xy,rot),ref in zip(rays,refs):
            uv=(centers-origin)@rot.T+principal
            delta=uv[idx]-xy[:,None,:]
            opacity=alpha[idx]*torch.exp(-.5*delta.square().sum(2)/sigma[idx].square())*(idx>=0)
            pred=composite(opacity,col[idx])
            loss=loss+fit_loss(pred,ref[pixel])/len(mats)
        reg=.007*shift.square().mean()+.023*(shift[a]-shift[:,None]).square().mean()
        reg+=.012*(col[a]-col[:,None]).abs().mean()+.006*(alpha-.8).square().mean()
        (loss+reg).backward()
        opt.step()
        if step%30==0 or step==steps-1:
            print('splat',step,float(loss.detach()),flush=True)
    disp=(2.8*offset.detach().tanh()).cpu().numpy()
    pos=start+disp
    size=(.26+.60*scale.detach().sigmoid()).cpu().numpy()
    opacity=logit.detach().sigmoid().cpu().numpy()
    col=colors.detach().sigmoid().cpu().numpy()
    np.savez_compressed(OUT/'gaussians.npz',center=pos,sigma=size,opacity=opacity,rgb=col,start=start)
    # Inverse warp the seed signed distance field with the fitted surface displacements.
    distance,ids=cKDTree(pos).query(points,k=12)
    w=np.exp(-.5*(distance/(size[ids]+.55))**2)*opacity[ids]
    move=(w[:,:,None]*disp[ids]).sum(1)/np.maximum(.001,w.sum(1,keepdims=True))
    sdf=nd.distance_transform_edt(grid)-nd.distance_transform_edt(~grid)
    inside=nd.map_coordinates(sdf,(points+OFFSET-move).T,order=1,mode='nearest')>0
    wc=np.exp(-.5*(distance/(size[ids]+.14))**2)*opacity[ids]
    ink=(wc[:,:,None]*col[ids]).sum(1)/np.maximum(1e-9,wc.sum(1,keepdims=True))
    ink[wc.sum(1)<.001]=rgb[wc.sum(1)<.001]
    return inside,ink


def hard_render(points,rgb,m):
    pixel,ids,depth=voxel_rays(points,m)
    order=np.lexsort((-depth,pixel))
    pixel,first=np.unique(pixel[order],return_index=True)
    result=np.zeros((H*W,4))
    result[pixel,:3]=rgb[ids[order[first]]]
    result[pixel,3]=1
    return result


def evaluate(label,points,rgb,mats,refs,prior):
    scores=[]
    for m,ref in zip(mats,refs):
        pred=hard_render(points,rgb,m)
        a,b=pred[:,3]>.5,ref[:,3]>.5
        iou=(a&b).sum()/(a|b).sum()
        error=np.abs(pred[:,:3]-ref[:,:3])[a|b].mean()
        scores.append([float(iou),float(error)])
    result=dict(count=len(points),views=scores,mean=np.mean(scores,axis=0).tolist(),
                added=len(set(map(tuple,points))-prior),removed=len(prior-set(map(tuple,points))))
    print(label,result,flush=True)
    return result


def clean(points,mask,rgb):
    grid=np.zeros(SHAPE,bool)
    grid[tuple((points[mask]+OFFSET).T)]=True
    labels,n=nd.label(grid)
    grid=labels==np.argmax(np.bincount(labels.ravel())[1:])+1
    grid=nd.binary_fill_holes(grid)
    xyz=np.argwhere(grid).astype(np.int32)-OFFSET
    # Fail rather than quietly rescale when an extremity has disappeared.
    assert xyz[:,2].min()==0 and xyz[:,2].max()==151,np.ptp(xyz[:,2])
    assert nd.label(grid)[1]==1
    return xyz,rgb[cKDTree(points).query(xyz)[1]]


def main():
    global OUT
    parser=argparse.ArgumentParser()
    parser.add_argument('--steps',type=int,default=120)
    parser.add_argument('--only',choices=('splat','voxels'))
    parser.add_argument('--holdout',action='store_true')
    args=parser.parse_args()
    if args.holdout:
        OUT=INPUT/'holdout'
        OUT.mkdir(exist_ok=True)
    seed=np.load(INPUT/'seed.npz')
    xyz=seed['xyz']
    grid=np.zeros(SHAPE,bool)
    grid[tuple((xyz+OFFSET).T)]=True
    mats,refs=calibrate(xyz)
    p=np.argwhere(nd.distance_transform_edt(~grid)<=3.5)-OFFSET
    inside=index_grid(grid,p)
    surface=index_grid(grid&~nd.binary_erosion(grid),p)
    n=3 if args.holdout else 4
    rgb=initial_colors(p,surface,mats[:n],refs[:n])
    prior=set(map(tuple,xyz))
    scores={}
    for name in ('seed','voxels','splat'):
        if args.only and name not in ('seed',args.only):
            continue
        torch.cuda.reset_peak_memory_stats()
        if name=='voxels':
            mask,ink=voxels(p,inside,rgb,mats[:n],tensor(refs[:n]),args.steps)
        elif name=='splat':
            mask,ink=gaussians(seed,p,rgb,mats[:n],tensor(refs[:n]),args.steps,grid)
        else:
            mask,ink=inside,rgb
        pts,colors=clean(p,mask,ink)
        np.savez_compressed(OUT/f'{name}_cells.npz',xyz=pts,rgb=colors.astype('f'))
        result=evaluate(name,pts,colors,mats,refs,prior)
        result['peak_mib']=round(torch.cuda.max_memory_allocated()/2**20)
        result['steps']=0 if name=='seed' else args.steps
        scores[name]=result
        (OUT/f'{name}_metrics.json').write_text(json.dumps(result,indent=2))
        torch.cuda.empty_cache()


if __name__=='__main__':
    main()
