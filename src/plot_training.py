from pathlib import Path
import argparse
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=argparse.ArgumentParser(); p.add_argument('--run',default='v2'); a=p.parse_args()
root=Path(__file__).resolve().parents[1]/'outputs/optimized'/a.run
h=pd.read_csv(root/'history.csv'); fig,ax=plt.subplots(1,3,figsize=(15,4))
for k in ['train_loss','val_loss']: ax[0].plot(h.epoch,h[k],label=k)
for k in ['train_accuracy','val_accuracy','val_macro_f1']: ax[1].plot(h.epoch,h[k],label=k)
ax[2].plot(h.epoch,h.lr,label='Learning rate'); ax[2].set_yscale('log')
for x,t in zip(ax,['Loss','Accuracy and F1','Learning rate']): x.set_title(t); x.set_xlabel('Epoch'); x.legend(); x.grid(alpha=.2)
fig.tight_layout(); fig.savefig(root/'training_curves.png',dpi=300); fig.savefig(root/'training_curves.svg')
