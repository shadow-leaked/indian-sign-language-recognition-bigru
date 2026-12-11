"""INCLUDE isolated-sign GRU baseline. CPU-friendly, resumable, no video copies.
Usage: python train_include_gru.py --mode tiny
       python train_include_gru.py --mode full
"""
from pathlib import Path
import argparse, csv, json, random, re
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'processed/landmarks/include_40class/landmarks_v1/landmark_extraction_report.csv'
OUT = ROOT / 'outputs/new_model'
SEED = 2026

def seed_all():
    random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)

def load_data():
    df = pd.read_csv(REPORT, encoding='utf-8-sig').sort_values('index').reset_index(drop=True)
    assert len(df)==800 and df.label.nunique()==40, 'Unexpected dataset size/classes'
    assert df.status.eq('OK').all(), 'Extraction report has failed rows'
    labels = sorted(df.label.unique())
    lut = {v:i for i,v in enumerate(labels)}
    x = np.stack([np.load(Path(p),allow_pickle=False) for p in df.feature_path])
    assert x.shape == (800,32,141) and np.isfinite(x).all()
    y = np.array([lut[v] for v in df.label],dtype=np.int64)
    return df, x.astype('float32'), y, labels

def make_split(y):
    # Deterministic stratified 70/15/15 approximately, each class >= 3 samples.
    rng = np.random.default_rng(SEED)
    train=[]; val=[]; test=[]
    for cls in np.unique(y):
        idx=np.where(y==cls)[0]; rng.shuffle(idx)
        n=len(idx); nv=max(2,round(n*.15)); nt=max(2,round(n*.15))
        test.extend(idx[:nt]); val.extend(idx[nt:nt+nv]); train.extend(idx[nt+nv:])
    return np.array(sorted(train)),np.array(sorted(val)),np.array(sorted(test))

class GRUClassifier(nn.Module):
    def __init__(self, classes=40):
        super().__init__()
        self.gru=nn.GRU(141,96,num_layers=2,batch_first=True,dropout=.15,bidirectional=True)
        self.head=nn.Sequential(nn.LayerNorm(192),nn.Linear(192,96),nn.ReLU(),nn.Dropout(.15),nn.Linear(96,classes))
    def forward(self,x):
        z,_=self.gru(x)
        return self.head(z.mean(dim=1))

def normalize(x,mean,std):
    # Preserve exact zero coordinates for absent detections; mask indicators unchanged.
    a=x.copy()
    present=(a[:,:,:138]!=0)
    a[:,:,:138]=np.where(present,(a[:,:,:138]-mean)/std,0)
    return np.clip(a,-10,10)

def train(args):
    seed_all(); torch.set_num_threads(min(4,torch.get_num_threads()))
    df,x,y,labels=load_data(); OUT.mkdir(parents=True,exist_ok=True)
    train_idx,val_idx,test_idx=make_split(y)
    split_file=OUT/'splits.csv'
    if not split_file.exists():
        mapping={int(i):'train' for i in train_idx}
        mapping.update({int(i):'val' for i in val_idx});mapping.update({int(i):'test' for i in test_idx})
        pd.DataFrame({'index':df['index'],'label':df['label'],'split':[mapping[i] for i in range(len(df))]}).to_csv(split_file,index=False)
    else:
        previous=pd.read_csv(split_file)
        assert previous.label.tolist()==df.label.tolist(), 'Existing split labels differ: stop and inspect'
        train_idx=np.where(previous.split.eq('train'))[0];val_idx=np.where(previous.split.eq('val'))[0];test_idx=np.where(previous.split.eq('test'))[0]
    if args.mode=='tiny':
        # 4 classes x 4 train samples; 16 training examples, same for validation.
        chosen=np.unique(y[train_idx])[:4]
        train_idx=np.concatenate([train_idx[y[train_idx]==c][:4] for c in chosen])
        val_idx=train_idx.copy()  # Intentional: diagnostic memorisation, not generalisation
        print('TINY DIAGNOSTIC: validation uses training samples; accuracy is NOT a held-out score')
    # Only train-set nonzero coordinate values determine normalisation.
    tr=x[train_idx,:,:138];nz=tr!=0
    vals=tr[nz]
    mean=float(vals.mean());std=float(max(vals.std(),1e-5))
    x=normalize(x,mean,std)
    device=torch.device('cpu')
    model=GRUClassifier(len(labels)).to(device)
    optimizer=torch.optim.AdamW(model.parameters(),lr=args.lr,weight_decay=1e-4)
    criterion=nn.CrossEntropyLoss()
    ckpt=OUT/f'{args.mode}_last.pt'; best=OUT/f'{args.mode}_best.pt'
    start=0;best_acc=-1.
    if ckpt.exists() and not args.restart:
        state=torch.load(ckpt,map_location='cpu',weights_only=True)
        assert state['labels']==labels and state['mean']==mean and state['std']==std, 'Checkpoint/data mismatch'
        model.load_state_dict(state['model']);optimizer.load_state_dict(state['optimizer'])
        start=state['epoch'];best_acc=state['best_acc']
        print('Resuming after epoch',start)
    def loader(indices,shuffle):
        return DataLoader(TensorDataset(torch.from_numpy(x[indices]),torch.from_numpy(y[indices])),batch_size=args.batch_size,shuffle=shuffle,num_workers=0)
    train_loader=loader(train_idx,True);val_loader=loader(val_idx,False)
    print('Mode:',args.mode,'train:',len(train_idx),'val:',len(val_idx),'test:',len(test_idx),'classes:',len(labels))
    for epoch in range(start,args.epochs):
        model.train();total=correct=0;loss_sum=0.
        for xb,yb in train_loader:
            optimizer.zero_grad();logits=model(xb);loss=criterion(logits,yb)
            loss.backward();nn.utils.clip_grad_norm_(model.parameters(),1.0);optimizer.step()
            n=len(yb);total+=n;correct+=int((logits.argmax(1)==yb).sum());loss_sum+=float(loss)*n
        model.eval();vc=vn=0;vl=0.
        with torch.no_grad():
            for xb,yb in val_loader:
                logits=model(xb);n=len(yb);vn+=n;vc+=int((logits.argmax(1)==yb).sum());vl+=float(criterion(logits,yb))*n
        acc=vc/vn
        print(f'Epoch {epoch+1:03d} train_loss={loss_sum/total:.4f} train_acc={correct/total:.1%} val_loss={vl/vn:.4f} val_acc={acc:.1%}',flush=True)
        state={'epoch':epoch+1,'model':model.state_dict(),'optimizer':optimizer.state_dict(), 'labels':labels,'mean':mean,'std':std,'best_acc':max(best_acc,acc),'mode':args.mode}
        torch.save(state,ckpt)
        if acc>best_acc:
            best_acc=acc;torch.save(state,best)
    if args.mode=='tiny':
        print('Tiny-set target: approach 100% TRAIN accuracy. If not, diagnose before full training.')
    else:
        print('Test set untouched. Evaluate best checkpoint only after model selection.')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--mode',choices=['tiny','full'],default='tiny')
    parser.add_argument('--epochs',type=int,default=100)
    parser.add_argument('--batch-size',type=int,default=8)
    parser.add_argument('--lr',type=float,default=.001)
    parser.add_argument('--restart',action='store_true')
    args=parser.parse_args()
    train(args)
