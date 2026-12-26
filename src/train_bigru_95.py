"""Expanded INCLUDE BiGRU research runner. Execute from the ISL project root.

check: validate features, annotations, and matched-count splits; no training.
train: select by validation macro-F1; never evaluate the test set.
evaluate: evaluate a completed run's frozen best model on its test set.
"""
import argparse
import hashlib
import json
import os
import random
import re
import time
from pathlib import Path
from collections import Counter
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import (accuracy_score, f1_score, precision_score, recall_score,
                             confusion_matrix, classification_report)

PARTS = ('train', 'validation', 'test')
EXPECTED = (1043, 293, 302)
REPORT = 'processed/landmarks/include_95class/landmarks_v1/landmark_extraction_report.csv'
SPLIT = 'experiments/signer_independent/signer_independent_split.csv'
BASE = 'outputs/research_95'

class GRUClassifier(nn.Module):
    def __init__(self, classes):
        super().__init__()
        self.gru = nn.GRU(141,96,num_layers=2,batch_first=True,dropout=.15,bidirectional=True)
        self.head = nn.Sequential(nn.LayerNorm(192),nn.Linear(192,96),nn.ReLU(),nn.Dropout(.15),nn.Linear(96,classes))
    def forward(self,x):
        return self.head(self.gru(x)[0].mean(dim=1))

def normalize(x,mean,std):
    x=x.copy(); a=x[...,:138]
    x[...,:138]=np.where(a!=0,(a-mean)/std,0)
    return np.clip(x,-10,10)

def augment(x):
    x=x.clone(); a=x[...,:138]; mask=a!=0
    scale=torch.empty((len(x),1,1)).uniform_(.95,1.05)
    x[...,:138]=torch.where(mask,a*scale+torch.randn_like(a)*.005,0.)
    return x

def require(ok,msg):
    if not ok: raise ValueError(msg)

def csv_read(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)

def atomic(path, fn):
    tmp=path.with_name(path.name+'.tmp')
    fn(tmp); os.replace(tmp,path)

def write_json(path,data):
    atomic(path,lambda p:p.write_text(json.dumps(data,indent=2),encoding='utf-8'))

def write_csv(path,df,index=False):
    atomic(path,lambda p:df.to_csv(p,index=index))

def data(root):
    report=root/REPORT; df=csv_read(report).sort_values('video_id').reset_index(drop=True)
    require(len(df)==1638 and df.label.nunique()==95 and df.signer_id.nunique()==10,'Unexpected dataset size/classes/signers')
    for k in ('video_id','video_path','feature_path'):
        require(df[k].is_unique and df[k].ne('').all(),f'Duplicate or blank {k}')
    require(df.status.eq('OK').all() and df.source.eq('fresh').all(),'Expected all fresh OK records')
    require(df.error.eq('').all(),'Extraction errors present')
    require(df.signer_id.ne('').all(),'Missing signer ID')
    for path,keys in [(root/SPLIT,['video_path','label','signer_id','split']),
                      (root/'signer_annotations.csv',['video_path','label','signer_id'])]:
        d=csv_read(path).set_index('video_id')
        require(d.index.is_unique and set(d.index)==set(df.video_id),f'ID mismatch: {path}')
        d=d.loc[df.video_id]
        for k in keys: require(np.array_equal(d[k].to_numpy(),df[k].to_numpy()),f'{k} mismatch: {path}')
    require(set(df.split)==set(PARTS),'Unexpected split names')
    groups=[set(df.loc[df.split.eq(p),'signer_id']) for p in PARTS]
    require(all(not groups[i]&groups[j] for i in range(3) for j in range(i)), 'Signer leakage')
    for p,n in zip(PARTS,EXPECTED):
        part=df[df.split.eq(p)]; require(len(part)==n and part.label.nunique()==95,f'Invalid {p} coverage')
    dup=csv_read(report.parent/'duplicate_content.csv')
    require(len(dup)==0,'Duplicate audit not empty; review before training')
    settings=json.loads((report.parent/'extraction_settings.json').read_text(encoding='utf-8-sig'))
    require(settings.get('policy')=='fresh_only','Expected fresh_only extraction settings')
    digest=hashlib.sha256(); digest.update(report.read_bytes()); digest.update(json.dumps(settings,sort_keys=True).encode())
    x=[]
    for r in df.itertuples():
        path=root/r.feature_path
        require(path.resolve().parent== (report.parent/'features').resolve(),f'Unexpected feature path {r.feature_path}')
        require(path.name==r.video_id+'.npy',f'Wrong feature name for {r.video_id}')
        raw=path.read_bytes(); digest.update(raw)
        a=np.load(path,allow_pickle=False)
        require(a.shape==(32,141) and a.dtype==np.float32 and np.isfinite(a).all(),f'Invalid array {r.video_id}')
        require(np.isin(a[:,138:141],[0,1]).all(),f'Invalid presence flags {r.video_id}')
        rates=np.array([float(r.left_hand_rate),float(r.right_hand_rate),float(r.pose_rate)])
        require(np.allclose(a[:,138:141].mean(0),rates,atol=.00006,rtol=0),f'Presence rate mismatch {r.video_id}')
        x.append(a)
    return df,np.stack(x),digest.hexdigest()

def video_split(df,seed):
    rng=np.random.default_rng(seed); out=df.copy(); out['split']=''
    for label,g in df.groupby('label',sort=True):
        ids=rng.permutation(g.index.to_numpy()); start=0
        for p in PARTS:
            n=int(g.split.eq(p).sum()); out.loc[ids[start:start+n],'split']=p; start+=n
    require(out.split.ne('').all(),'Incomplete random split')
    require(pd.crosstab(out.label,out.split).equals(pd.crosstab(df.label,df.split)),'Matched class counts failed')
    require(bool(set(out.loc[out.split.eq('train'),'signer_id']) & set(out.loc[out.split.eq('test'),'signer_id'])),'Random split unexpectedly has no overlap')
    return out

def show(df):
    for p in PARTS:
        d=df[df.split.eq(p)]; print(p,len(d),'videos;',d.label.nunique(),'classes;',d.signer_id.nunique(),'signer IDs; min/class',d.label.value_counts().min())
    print('Train/test signer overlap:',sorted(set(df.loc[df.split.eq('train'),'signer_id']) & set(df.loc[df.split.eq('test'),'signer_id'])))

def seed_all(seed):
    random.seed(seed); np.random.seed(seed); torch.manual_seed(seed)

def metrics(y,p,classes):
    labels=list(range(classes))
    return dict(accuracy=float(accuracy_score(y,p)),macro_f1=float(f1_score(y,p,labels=labels,average='macro',zero_division=0)),macro_precision=float(precision_score(y,p,labels=labels,average='macro',zero_division=0)),macro_recall=float(recall_score(y,p,labels=labels,average='macro',zero_division=0)))

def predict(model,x,y,batch=8):
    model.eval(); pred=[]; loss=0.; ce=nn.CrossEntropyLoss()
    with torch.inference_mode():
        for xb,yb in DataLoader(TensorDataset(torch.from_numpy(x),torch.from_numpy(y)),batch_size=batch):
            logits=model(xb); loss+=float(ce(logits,yb))*len(yb); pred.extend(logits.argmax(1).tolist())
    return np.asarray(pred),loss/len(y)

def train(args,df,x,fingerprint,out):
    labels=sorted(df.label.unique()); lut={l:i for i,l in enumerate(labels)}
    y=np.array([lut[l] for l in df.label],dtype=np.int64)
    tr=df.split.eq('train').to_numpy(); va=df.split.eq('validation').to_numpy()
    tx,ty=x[tr],y[tr]; vx,vy=x[va],y[va]
    vals=tx[...,:138]; vals=vals[vals!=0]; mean=float(vals.mean()); std=float(max(vals.std(),1e-5))
    require(np.isfinite([mean,std]).all(),'Invalid training normalization')
    vx=normalize(vx,mean,std)
    conf=dict(protocol=args.protocol,seed=args.seed,split_seed=args.split_seed,epochs=args.epochs,patience=args.patience,augmentation=not args.no_augmentation,threads=args.threads,dataset_sha256=fingerprint,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),torch=str(torch.__version__),numpy=str(np.__version__),mean=mean,std=std,labels=labels,architecture='BiGRU 141-96x2 bidirectional, mean pool, 192-96-head',batch_size=8,lr=.001)
    seed_all(args.seed); model=GRUClassifier(len(labels)); opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=1e-4)
    scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,mode='max',factor=.5,patience=4,min_lr=1e-5)
    lossfn=nn.CrossEntropyLoss(); history=[]; best=-1.; stale=0; best_state=None; best_epoch=0; start=1
    if args.resume:
        require((out/'last.pt').is_file(),'No checkpoint to resume')
        require(json.loads((out/'config.json').read_text())==conf,'Resume configuration or dataset changed')
        require(csv_read(out/'split.csv').equals(df.astype(str)),'Resume split changed')
        state=torch.load(out/'last.pt',map_location='cpu',weights_only=True)
        require(not state['finished'],'Run already completed; evaluate or choose new run name')
        model.load_state_dict(state['model']); opt.load_state_dict(state['optimizer']); scheduler.load_state_dict(state['scheduler'])
        history=state['history']; best=state['best']; stale=state['stale']; best_state=state['best_state']; best_epoch=state['best_epoch']; start=state['epoch']+1
    else:
        out.mkdir(parents=True,exist_ok=False); write_json(out/'config.json',conf); write_csv(out/'split.csv',df)
    for epoch in range(start,args.epochs+1):
        seed_all((args.seed+epoch)%(2**32)); model.train(); loss_sum=correct=0; lr=opt.param_groups[0]['lr']
        loader=DataLoader(TensorDataset(torch.from_numpy(tx),torch.from_numpy(ty)),batch_size=8,shuffle=True)
        for xb,yb in loader:
            if not args.no_augmentation: xb=augment(xb)
            xb=torch.from_numpy(normalize(xb.numpy(),mean,std)); opt.zero_grad(); logits=model(xb); loss=lossfn(logits,yb); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(),1.); opt.step()
            loss_sum+=float(loss.detach())*len(yb); correct+=int((logits.argmax(1)==yb).sum())
        pred,vl=predict(model,vx,vy); m=metrics(vy,pred,len(labels)); f1=m['macro_f1']; scheduler.step(f1)
        row=dict(epoch=epoch,lr=lr,train_loss=loss_sum/len(ty),train_accuracy=correct/len(ty),val_loss=vl,**{'val_'+k:v for k,v in m.items()}); history.append(row)
        if f1>best:
            best=f1; stale=0; best_epoch=epoch; best_state={k:v.detach().clone() for k,v in model.state_dict().items()}
        else: stale+=1
        finished=epoch==args.epochs or stale>=args.patience
        state=dict(model=model.state_dict(),optimizer=opt.state_dict(),scheduler=scheduler.state_dict(),history=history,best=best,stale=stale,best_state=best_state,best_epoch=best_epoch,epoch=epoch,finished=finished)
        atomic(out/'last.pt',lambda p:torch.save(state,p)); write_csv(out/'history.csv',pd.DataFrame(history))
        atomic(out/'full_best.pt',lambda p:torch.save(dict(model=best_state,labels=labels,mean=mean,std=std,epoch=best_epoch,best_f1=best,mode='full'),p))
        print(f'Epoch {epoch:03d} | train loss {row["train_loss"]:.4f} | val accuracy {m["accuracy"]:.4f} | val macro F1 {f1:.4f} | best {best:.4f}',flush=True)
        if finished: break
    print('Training complete. Best validation macro F1:',best,'epoch:',best_epoch,'output:',out)

def evaluate(args,df,x,fingerprint,out):
    conf=json.loads((out/'config.json').read_text()); require(conf['dataset_sha256']==fingerprint,'Dataset changed after training')
    require(conf['protocol']==args.protocol and conf['seed']==args.seed and conf['split_seed']==args.split_seed,'Wrong evaluation configuration')
    require(csv_read(out/'split.csv').equals(df.astype(str)),'Evaluation split changed')
    state=torch.load(out/'last.pt',map_location='cpu',weights_only=True); require(state['finished'],'Training not complete')
    require(conf['epochs']>1,'Pilot checkpoints are not for research test evaluation')
    labels=conf['labels']; lut={l:i for i,l in enumerate(labels)}
    te=df.split.eq('test').to_numpy(); d=df[te].copy(); y=np.array([lut[l] for l in d.label],dtype=np.int64)
    model=GRUClassifier(len(labels)); model.load_state_dict(state['best_state']); pred,loss=predict(model,normalize(x[te],conf['mean'],conf['std']),y)
    d['predicted_label']=[labels[i] for i in pred]; d['correct']=pred==y; write_csv(out/'test_predictions.csv',d)
    m=metrics(y,pred,len(labels)); m.update(loss=loss,n=len(y),best_epoch=state['best_epoch']); write_json(out/'test_metrics.json',m)
    write_csv(out/'test_confusion_matrix.csv',pd.DataFrame(confusion_matrix(y,pred,labels=range(len(labels))),index=labels,columns=labels),index=True)
    cr=classification_report(y,pred,labels=range(len(labels)),target_names=labels,zero_division=0,output_dict=True); write_csv(out/'test_classification_report.csv',pd.DataFrame(cr).T,index=True)
    groups=[]
    for sid,g in d.groupby('signer_id'):
        gy=np.array([lut[l] for l in g.label]); gp=np.array([lut[l] for l in g.predicted_label]); groups.append(dict(signer_id=sid,videos=len(g),classes=g.label.nunique(),accuracy=float(accuracy_score(gy,gp)),macro_f1_observed_classes=float(f1_score(gy,gp,labels=np.unique(gy),average='macro',zero_division=0))))
    write_csv(out/'test_per_signer.csv',pd.DataFrame(groups)); print(json.dumps(m,indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('action',choices=['check','train','evaluate']); p.add_argument('--root',type=Path,default=Path.cwd()); p.add_argument('--protocol',choices=['video','signer'],default='signer'); p.add_argument('--run',default='seed2026'); p.add_argument('--seed',type=int,default=2026); p.add_argument('--split-seed',type=int,default=2026); p.add_argument('--epochs',type=int,default=100); p.add_argument('--patience',type=int,default=15); p.add_argument('--threads',type=int,default=4); p.add_argument('--no-augmentation',action='store_true'); p.add_argument('--resume',action='store_true'); a=p.parse_args()
    require(re.fullmatch(r'[A-Za-z0-9_-]+',a.run) is not None,'Invalid run name'); require(min(a.epochs,a.patience,a.threads)>0 and 0<=a.seed<2**32 and 0<=a.split_seed<2**32,'Invalid arguments'); torch.set_num_threads(a.threads)
    root=a.root.resolve(); df,x,fingerprint=data(root); random_df=video_split(df,a.split_seed)
    print('Validated',len(df),'float32 arrays',x.shape,'dataset digest',fingerprint); print('Signer-independent:'); show(df); print('Video-level:'); show(random_df)
    if a.action=='check': return
    if a.protocol=='video': df=random_df
    out=root/BASE/a.protocol/a.run
    if a.action=='train': train(a,df,x,fingerprint,out)
    else: evaluate(a,df,x,fingerprint,out)

if __name__=='__main__': main()
