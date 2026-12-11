"""Offline candidate training. Never deploys or modifies the source checkpoint."""
import hashlib, json, sqlite3, sys, random
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader, TensorDataset
from app import config, metadata
from app.core.recognition import GRUClassifier

def require(ok, message):
    if not ok: raise ValueError(message)

def approved(db, labels):
    rows=db.execute("SELECT c.id,c.corrected,c.landmarks FROM captures c JOIN reviews r ON c.id=r.capture_id WHERE r.state='approved' ORDER BY c.score ASC, c.id").fetchall()
    result=[]; seen=set()
    for ident,label,blob in rows:
        require(label in labels and blob and len(blob)==32*141*4,'Invalid approved sample')
        x=np.frombuffer(blob,dtype='<f4').reshape(32,141).copy()
        require(np.isfinite(x).all() and np.isin(x[:,138:], [0,1]).all() and np.maximum(x[:,138],x[:,139]).mean()>=.25,'Invalid landmark quality')
        digest=hashlib.sha256(blob).hexdigest()
        require(digest not in seen,'Duplicate approved sample'); seen.add(digest)
        result.append((ident,label,x))
    return result

def run(out):
    random.seed(2026); np.random.seed(2026); torch.manual_seed(2026); torch.set_num_threads(4)
    p=config.BASE_MODEL_PATH
    require(hashlib.sha256(p.read_bytes()).hexdigest().upper()==metadata.MODEL_SHA256,'Base hash mismatch')
    state=torch.load(p,map_location='cpu',weights_only=True); labels=list(state['labels']); lut={v:i for i,v in enumerate(labels)}
    mean,std=float(state['mean']),float(state['std']); require(np.isfinite([mean,std]).all() and std>0,'Invalid normalization')
    report=config.ROOT/'processed/landmarks/include_40class/landmarks_v1/landmark_extraction_report.csv'
    df=pd.read_csv(report).sort_values('index').reset_index(drop=True); splits=pd.read_csv(config.ROOT/'outputs/new_model/splits.csv')
    require(len(df)==800 and df['index'].is_unique and df['index'].equals(splits['index']) and df.label.equals(splits.label) and df.status.eq('OK').all(),'Dataset alignment failed')
    require(set(splits.split)=={'train','val','test'} and set(df.label)==set(labels),'Invalid split or labels')
    def load(part):
        rows=df.loc[splits.split.eq(part)]
        x=np.stack([np.load(report.parent/'features'/Path(str(s).replace('\\','/')).name,allow_pickle=False) for s in rows.feature_path]).astype('float32')
        require(x.shape==(len(rows),32,141) and np.isfinite(x).all(),'Invalid replay data')
        return x,np.array([lut[v] for v in rows.label],dtype=np.int64)
    x,y=load('train'); vx,vy=load('val'); require(len(x)==568 and len(vx)==116,'Unexpected split size')
    with sqlite3.connect(config.DATABASE_PATH) as db: rows=approved(db,labels)
    require(len(rows)>=100,'At least 100 approved samples required')
    # Limit each feedback class to 20 samples; preserve all original training examples.
    counts={}; selected=[]
    for row in rows:
        if counts.get(row[1],0)<20: selected.append(row); counts[row[1]]=counts.get(row[1],0)+1
    require(len(selected)>=100,'Need 100 approved samples after per-class cap of 20')
    x=np.concatenate([x,np.stack([r[2] for r in selected])]); y=np.concatenate([y,np.array([lut[r[1]] for r in selected],dtype=np.int64)])
    def norm(a):
        a=a.copy(); v=a[...,:138]; v[:]=np.where(v!=0,(v-mean)/std,0); return np.clip(a,-10,10)
    train=DataLoader(TensorDataset(torch.from_numpy(norm(x)),torch.from_numpy(y)),batch_size=8,shuffle=True)
    val=DataLoader(TensorDataset(torch.from_numpy(norm(vx)),torch.from_numpy(vy)),batch_size=8)
    model=GRUClassifier(len(labels)); model.load_state_dict(state['model'],strict=True)
    def evaluate():
        model.eval(); pred=[]
        with torch.inference_mode():
            for a,b in val: pred.extend(model(a).argmax(1).tolist())
        return {'accuracy':float(np.mean(np.array(pred)==vy)),'macro_f1':float(f1_score(vy,pred,labels=list(range(len(labels))),average='macro',zero_division=0)),'class_recall':{l:float(np.mean(np.array(pred)[vy==i]==i)) if (vy==i).any() else None for i,l in enumerate(labels)}}
    baseline=evaluate(); opt=torch.optim.AdamW(model.parameters(),lr=1e-4,weight_decay=1e-4); best=-1; stale=0; history=[]
    out.mkdir(parents=True,exist_ok=False)
    for epoch in range(1,16):
        model.train(); total=0
        for a,b in train:
            opt.zero_grad(); loss=torch.nn.functional.cross_entropy(model(a),b); loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),1.); opt.step(); total+=float(loss.detach())*len(b)
        metrics=evaluate(); history.append({'epoch':epoch,'loss':total/len(y),**metrics}); print(f'Epoch {epoch}/15 | validation F1 {metrics["macro_f1"]:.4f}',flush=True)
        if metrics['macro_f1']>best:
            best=metrics['macro_f1']; stale=0; chosen=metrics; chosen_epoch=epoch
            torch.save(dict(model=model.state_dict(),labels=labels,mean=mean,std=std,epoch=epoch,best_acc=metrics['accuracy'],best_f1=best,mode='full'),out/'candidate.pt')
        else: stale+=1
        if stale>=4: break
    require(hashlib.sha256(p.read_bytes()).hexdigest().upper()==metadata.MODEL_SHA256,'Base checkpoint changed')
    manifest=dict(status='experimental_not_deployable',parent_sha256=metadata.MODEL_SHA256,sha256=hashlib.sha256((out/'candidate.pt').read_bytes()).hexdigest(),baseline=baseline,candidate=chosen,epoch=chosen_epoch,feedback_ids=[r[0] for r in selected],feedback_counts=counts,replay_count=568,history=history,evaluation='historical validation only; not independent')
    tmp=out/'manifest.tmp'; tmp.write_text(json.dumps(manifest,indent=2),encoding='utf-8'); tmp.replace(out/'manifest.json'); print('Candidate saved; deployment disabled.',flush=True)

if __name__=='__main__': run(Path(sys.argv[1]))
