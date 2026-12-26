"""Validation-only follow-up BiGRU ablation. Run from project root via run_logged.py.
Requires the unchanged src/train_bigru_95.py. No test predictions are computed.
"""
import argparse, hashlib, json, re, os
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
import train_bigru_95 as base

VARIANTS=('control','handshape','motion','robust')
OUT='outputs/research_95_robust/validation'

def presence(x):
    """Per-coordinate mask; hand flags are authoritative, pose points use zero-pair sentinel."""
    hands=np.repeat(x[...,138:140]>0,63,axis=-1)
    pose=x[...,126:138].reshape(*x.shape[:-1],6,2)
    pm=np.repeat((np.any(pose!=0,axis=-1)&(x[...,140:141]>0)),2,axis=-1)
    return np.concatenate([hands,pm],axis=-1)

def representation(x,variant):
    x=np.asarray(x,dtype=np.float32); mask=presence(x)
    raw=np.where(mask,x[...,:138],0); local=[]; lm=[]
    for j in range(2):
        h=raw[...,j*63:(j+1)*63].reshape(*x.shape[:-1],21,3)
        # preserve body-relative positions in raw; add wrist-relative palm-scaled shape
        delta=h[...,1:,:]-h[...,:1,:]
        scale=np.maximum(np.linalg.norm(h[...,9,:]-h[...,0,:],axis=-1),.05)
        ok=(x[...,138+j]>0)
        local.append(np.where(ok[...,None,None],delta/scale[...,None,None],0).reshape(*x.shape[:-1],60))
        lm.append(np.repeat(ok[...,None],60,axis=-1))
    parts=[raw,*local] if variant!='control' else [raw]; masks=[mask,*lm] if variant!='control' else [mask]
    if variant in ('motion','robust'):
        delta=np.zeros_like(raw); dm=np.zeros_like(mask)
        dm[:,1:]=mask[:,1:]&mask[:,:-1]
        delta[:,1:]=np.where(dm[:,1:],raw[:,1:]-raw[:,:-1],0)
        parts.append(delta); masks.append(dm)
    return np.concatenate(parts,axis=-1).astype(np.float32),np.concatenate(masks,axis=-1),x[...,138:141]

def stats(x,variant):
    f,m,_=representation(x,variant); count=m.sum(axis=(0,1)); den=np.maximum(count,1)
    mean=(np.where(m,f,0).sum(axis=(0,1),dtype=np.float64)/den)
    var=(np.where(m,(f-mean)**2,0).sum(axis=(0,1))/den)
    # Constant/unobserved features use unit scale, not an amplified epsilon.
    std=np.where(var>1e-8,np.sqrt(var),1)
    return mean.astype(np.float32),std.astype(np.float32)

def transform(x,variant,mean,std):
    f,m,flags=representation(x,variant)
    z=np.where(m,np.clip((f-mean)/std,-10,10),0)
    return np.concatenate([z,flags],axis=-1).astype(np.float32)

def augment_raw(x,variant,rng):
    # Baseline-style mild spatial jitter for all stages; only robust adds temporal warp/dropout.
    x=x.copy(); m=presence(x)
    a=x[...,:138]; scale=rng.uniform(.95,1.05,size=(len(x),1,1))
    a[:]=np.where(m,a*scale+rng.normal(0,.005,size=a.shape),0)
    if variant=='robust':
        for b in range(len(x)):
            if rng.random()<.5:
                # Monotone endpoint-preserving resampling; nearest frame avoids inventing hand detections.
                grid=np.linspace(0,1,x.shape[1]); idx=np.rint(grid**rng.uniform(.75,1.35)*(x.shape[1]-1)).astype(int)
                x[b]=x[b,idx]
            for h in range(2):
                if rng.random()<.35:
                    length=int(rng.integers(1,7)); start=int(rng.integers(0,x.shape[1]-length+1))
                    x[b,start:start+length,h*63:(h+1)*63]=0
                    x[b,start:start+length,138+h]=0
    return x

class Model(nn.Module):
    def __init__(self,dim,classes):
        super().__init__(); self.gru=nn.GRU(dim,96,num_layers=2,batch_first=True,dropout=.15,bidirectional=True)
        self.head=nn.Sequential(nn.LayerNorm(192),nn.Linear(192,96),nn.ReLU(),nn.Dropout(.15),nn.Linear(96,classes))
    def forward(self,x): return self.head(self.gru(x)[0].mean(1))

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def prepare(df,x,variant):
    labels=sorted(df.loc[df.split.eq('train'),'label'].unique()); lut={v:i for i,v in enumerate(labels)}
    tr=df.split.eq('train').to_numpy(); va=df.split.eq('validation').to_numpy()
    tx=x[tr]; ty=np.array([lut[v] for v in df.loc[tr,'label']],dtype=np.int64)
    mean,std=stats(tx,variant); vx=transform(x[va],variant,mean,std); vy=np.array([lut[v] for v in df.loc[va,'label']],dtype=np.int64)
    return tx,ty,vx,vy,mean,std,labels

def train(a,df,x,fingerprint,out):
    tx,ty,vx,vy,mean,std,labels=prepare(df,x,a.variant)
    config=dict(variant=a.variant,seed=a.seed,epochs=a.epochs,patience=a.patience,threads=a.threads,dim=vx.shape[-1],labels=labels,mean=mean.tolist(),std=std.tolist(),dataset_sha256=fingerprint,source_sha256=sha(__file__),base_sha256=sha(base.__file__),torch=str(torch.__version__),numpy=str(np.__version__),protocol='signer',selection='validation_macro_f1',batch_size=8,lr=.001)
    base.seed_all(a.seed); model=Model(vx.shape[-1],len(labels)); opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=1e-4)
    sch=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,mode='max',factor=.5,patience=4,min_lr=1e-5); ce=nn.CrossEntropyLoss()
    history=[]; best=-1.; best_epoch=0; best_state=None; stale=0; start=1
    if a.resume:
        base.require(json.loads((out/'config.json').read_text())==config,'Resume config differs')
        s=torch.load(out/'last.pt',map_location='cpu',weights_only=True)
        if s['finished']:
            print('Already complete; restoring reports from checkpoint.'); publish(out,s,config,df,vx,vy); return
        model.load_state_dict(s['model']); opt.load_state_dict(s['optimizer']); sch.load_state_dict(s['scheduler'])
        history=s['history']; best=s['best']; best_epoch=s['best_epoch']; best_state=s['best_state']; stale=s['stale']; start=s['epoch']+1
    else:
        out.mkdir(parents=True,exist_ok=False); base.write_json(out/'config.json',config); base.write_csv(out/'split.csv',df)
    for epoch in range(start,a.epochs+1):
        base.seed_all((a.seed+epoch)%(2**32)); rng=np.random.default_rng(a.seed+epoch); model.train(); total=correct=0; lr=opt.param_groups[0]['lr']
        loader=DataLoader(TensorDataset(torch.from_numpy(tx),torch.from_numpy(ty)),batch_size=8,shuffle=True)
        for xb,yb in loader:
            z=transform(augment_raw(xb.numpy(),a.variant,rng),a.variant,mean,std)
            opt.zero_grad(); logits=model(torch.from_numpy(z)); loss=ce(logits,yb); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(),1.); opt.step()
            total+=float(loss.detach())*len(yb); correct+=int((logits.argmax(1)==yb).sum())
        pred,vl=base.predict(model,vx,vy); m=base.metrics(vy,pred,len(labels)); f1=m['macro_f1']; sch.step(f1)
        row=dict(epoch=epoch,lr=lr,train_loss=total/len(ty),train_accuracy=correct/len(ty),val_loss=vl,**{'val_'+k:v for k,v in m.items()}); history.append(row)
        if f1>best:
            best=f1; best_epoch=epoch; stale=0; best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
        else: stale+=1
        finished=epoch==a.epochs or stale>=a.patience
        s=dict(model=model.state_dict(),optimizer=opt.state_dict(),scheduler=sch.state_dict(),history=history,best=best,best_epoch=best_epoch,best_state=best_state,stale=stale,epoch=epoch,finished=finished)
        base.atomic(out/'last.pt',lambda p:torch.save(s,p)); base.write_csv(out/'history.csv',pd.DataFrame(history))
        print(f'Epoch {epoch:03d} | loss {row["train_loss"]:.4f} | val accuracy {m["accuracy"]:.4f} | val macro F1 {f1:.4f}',flush=True)
        if finished: break
    publish(out,s,config,df,vx,vy)

def publish(out,s,config,df,vx,vy):
    labels=config['labels']; model=Model(config['dim'],len(labels)); model.load_state_dict(s['best_state']); pred,loss=base.predict(model,vx,vy)
    d=df[df.split.eq('validation')].copy(); d['predicted_label']=[labels[i] for i in pred]; d['correct']=pred==vy
    base.write_csv(out/'validation_predictions.csv',d); base.write_csv(out/'history.csv',pd.DataFrame(s['history']))
    m=base.metrics(vy,pred,len(labels)); m.update(variant=config['variant'],seed=config['seed'],n=len(vy),loss=loss,best_epoch=s['best_epoch'],pilot=config['epochs']==1,parameters=sum(p.numel() for p in model.parameters()))
    base.atomic(out/'full_best.pt',lambda p:torch.save(dict(model=s['best_state'],config=config,epoch=s['best_epoch']),p)); base.write_json(out/'validation_metrics.json',m); print(json.dumps(m,indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('action',choices=['check','train']); p.add_argument('--root',type=Path,default=Path.cwd()); p.add_argument('--variant',choices=VARIANTS,default='handshape'); p.add_argument('--seed',type=int,default=2026); p.add_argument('--run',default='seed2026'); p.add_argument('--epochs',type=int,default=100); p.add_argument('--patience',type=int,default=15); p.add_argument('--threads',type=int,default=4); p.add_argument('--resume',action='store_true'); a=p.parse_args()
    base.require(re.fullmatch(r'[A-Za-z0-9_-]+',a.run) is not None and min(a.epochs,a.patience,a.threads)>0 and 0<=a.seed<2**32,'Invalid arguments'); torch.set_num_threads(a.threads)
    root=a.root.resolve(); df,x,digest=base.data(root); print('Validated dataset:',digest,'; test predictions disabled')
    if a.action=='check':
        for v in VARIANTS:
            tx,ty,vx,vy,mean,std,labels=prepare(df,x,v); z=transform(augment_raw(tx[:8],v,np.random.default_rng(a.seed)),v,mean,std)
            base.require(np.isfinite(z).all() and np.isfinite(vx).all(),'Nonfinite transformed inputs'); print(v,'train',len(tx),'validation',len(vx),'input',vx.shape[1:])
        return
    train(a,df,x,digest,root/OUT/a.variant/a.run)
if __name__=='__main__': main()
