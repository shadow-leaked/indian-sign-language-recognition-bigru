"""CPU BiGRU experiment; preserves baseline and selects on validation only."""
from pathlib import Path
import argparse, json, random
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.metrics import f1_score, precision_score, recall_score

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'processed/landmarks/include_40class/landmarks_v1/landmark_extraction_report.csv'
BASE = ROOT / 'outputs/new_model'

class GRUClassifier(nn.Module):
    def __init__(self, classes=40):
        super().__init__()
        self.gru = nn.GRU(141, 96, num_layers=2, batch_first=True, dropout=.15, bidirectional=True)
        self.head = nn.Sequential(nn.LayerNorm(192), nn.Linear(192,96), nn.ReLU(), nn.Dropout(.15), nn.Linear(96,classes))
    def forward(self,x):
        return self.head(self.gru(x)[0].mean(dim=1))

def normalize(x,mean,std):
    x=x.copy(); a=x[..., :138]
    x[..., :138]=np.where(a!=0,(a-mean)/std,0)
    return np.clip(x,-10,10)

def augment(x):
    # Conservative clip-wide scaling and small noise; preserve zero sentinels and flags.
    x=x.clone(); a=x[..., :138]; mask=a!=0
    scale=torch.empty((len(x),1,1)).uniform_(.95,1.05)
    x[..., :138]=torch.where(mask,a*scale+torch.randn_like(a)*.005,0.)
    return x

def main():
    p=argparse.ArgumentParser(); p.add_argument('--run',default='v2'); p.add_argument('--epochs',type=int,default=100); p.add_argument('--seed',type=int,default=2026); p.add_argument('--no-augmentation',action='store_true'); p.add_argument('--patience',type=int,default=15); args=p.parse_args()
    if not args.run.isidentifier() or min(args.epochs,args.patience)<1: p.error('Invalid run name or epoch/patience')
    random.seed(args.seed); np.random.seed(args.seed); torch.manual_seed(args.seed); torch.set_num_threads(min(4,torch.get_num_threads()))
    df=pd.read_csv(REPORT).sort_values('index').reset_index(drop=True)
    splits=pd.read_csv(BASE/'splits.csv')
    assert df['index'].is_unique and df['index'].equals(splits['index']) and df.label.equals(splits.label)
    assert len(df)==800 and df.label.nunique()==40 and df.status.eq('OK').all()
    assert set(splits.split)=={'train','val','test'}
    labels=sorted(df.label.unique()); lut={v:i for i,v in enumerate(labels)}
    # Resolve moved feature files by basename in the known feature directory.
    def load(part):
        rows=df.loc[splits.split.eq(part)]
        x=np.stack([np.load(REPORT.parent/'features'/Path(str(s).replace('\\','/')).name,allow_pickle=False) for s in rows.feature_path]).astype('float32')
        assert x.shape==(len(rows),32,141) and np.isfinite(x).all()
        y=np.array([lut[v] for v in rows.label],dtype=np.int64)
        assert len(set(y))==len(labels)
        return x,y
    x,y=load('train'); vx,vy=load('val')
    vals=x[...,:138]; vals=vals[vals!=0]; mean=float(vals.mean()); std=float(max(vals.std(),1e-5)); assert np.isfinite([mean,std]).all()
    vx=normalize(vx,mean,std)
    train=DataLoader(TensorDataset(torch.from_numpy(x),torch.from_numpy(y)),batch_size=8,shuffle=True)
    val=DataLoader(TensorDataset(torch.from_numpy(vx),torch.from_numpy(vy)),batch_size=8)
    out=ROOT/'outputs/optimized'/args.run; out.mkdir(parents=True,exist_ok=False)
    (out/'config.json').write_text(json.dumps(vars(args),indent=2))
    model=GRUClassifier(len(labels)); opt=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=1e-4)
    scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,mode='max',factor=.5,patience=4,min_lr=1e-5)
    lossfn=nn.CrossEntropyLoss(); best=-1.; stale=0; history=[]
    for epoch in range(1,args.epochs+1):
        model.train(); loss_sum=correct=0; lr=opt.param_groups[0]['lr']
        for xb,yb in train:
            if not args.no_augmentation: xb=augment(xb)
            xb=torch.from_numpy(normalize(xb.numpy(),mean,std)); opt.zero_grad(); logits=model(xb); loss=lossfn(logits,yb); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(),1.); opt.step()
            loss_sum+=loss.item()*len(yb); correct+=int((logits.argmax(1)==yb).sum())
        model.eval(); pred=[]; vl=0.
        with torch.inference_mode():
            for xb,yb in val:
                logits=model(xb); vl+=lossfn(logits,yb).item()*len(yb); pred.extend(logits.argmax(1).tolist())
        acc=float(np.mean(np.array(pred)==vy)); f1=float(f1_score(vy,pred,average='macro',zero_division=0)); scheduler.step(f1)
        row=dict(epoch=epoch,lr=lr,train_loss=loss_sum/len(y),train_accuracy=correct/len(y),val_loss=vl/len(vy),val_accuracy=acc,val_macro_f1=f1,val_macro_precision=float(precision_score(vy,pred,average='macro',zero_division=0)),val_macro_recall=float(recall_score(vy,pred,average='macro',zero_division=0)))
        history.append(row); pd.DataFrame(history).to_csv(out/'history.csv',index=False); print(row,flush=True)
        if f1>best:
            best=f1; stale=0
            torch.save(dict(model=model.state_dict(),labels=labels,mean=mean,std=std,epoch=epoch,best_acc=acc,best_f1=f1,mode='full'),out/'full_best.pt')
            pd.DataFrame({'actual_label':[labels[i] for i in vy],'predicted_label':[labels[i] for i in pred]}).to_csv(out/'validation_predictions.csv',index=False)
        else: stale+=1
        if stale>=args.patience: break
    print('Best validation macro F1:',best,'Output:',out)

if __name__=='__main__': main()
