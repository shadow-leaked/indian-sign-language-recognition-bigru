"""Frozen-model image-space environmental stress test for the 95-class ISL study.
Run from the project root; keep train_bigru_95.py and extract_landmarks_95.py unchanged.
Pilot uses validation clips only. Full runs use each model's own frozen test partition.
"""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
import cv2
import train_bigru_95 as tr
import extract_landmarks_95 as ex

CONDITIONS = {
    'clean': {},
    'low_brightness': {'gain': 0.5},
    'high_brightness': {'gain': 1.4},
    'gaussian_blur': {'sigma': 2.0, 'kernel': 13},
    'low_resolution': {'scale': 0.25},
    'gaussian_noise': {'std': 12.0},
}
NOISE_SEED = 2026


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def perturb(rgb, condition, video_id, frame_index):
    if condition == 'clean':
        return rgb
    if condition in ('low_brightness', 'high_brightness'):
        return np.clip(rgb.astype(np.float32)*CONDITIONS[condition]['gain'], 0, 255).astype(np.uint8)
    if condition == 'gaussian_blur':
        return cv2.GaussianBlur(rgb, (13,13), 2.0, borderType=cv2.BORDER_REFLECT_101)
    if condition == 'low_resolution':
        h,w = rgb.shape[:2]
        small = cv2.resize(rgb,(max(1,round(w*.25)),max(1,round(h*.25))),interpolation=cv2.INTER_AREA)
        return cv2.resize(small,(w,h),interpolation=cv2.INTER_LINEAR)
    if condition == 'gaussian_noise':
        key = f'{NOISE_SEED}:{video_id}:{frame_index}'.encode()
        seed = int.from_bytes(hashlib.sha256(key).digest()[:8],'little')
        rng = np.random.default_rng(seed)
        return np.clip(rgb.astype(np.float32)+rng.normal(0,12,rgb.shape),0,255).astype(np.uint8)
    raise ValueError(f'Unknown condition: {condition}')


def extract_transformed(path, condition, vid, sampler):
    # Reuse the original extractor's exact normalization and MediaPipe options.
    # Only the decoded, resized RGB images entering MediaPipe are changed.
    original = ex.sample_video
    try:
        ex.sample_video = lambda p: [perturb(frame,condition,vid,i) for i,frame in enumerate(sampler(p))]
        return ex.extract_one(path)
    finally:
        ex.sample_video = original


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def load_run(root, protocol, run, df, fingerprint):
    folder = root/tr.BASE/protocol/run
    conf = read_json(folder/'config.json')
    tr.require(conf['protocol']==protocol and conf['dataset_sha256']==fingerprint,'Wrong model or changed dataset')
    tr.require(conf['source_sha256']==digest(Path(tr.__file__)),'Training source differs from original run; restore it')
    tr.require(conf['torch']==str(torch.__version__) and conf['numpy']==str(np.__version__),'Training dependency versions changed')
    expected = tr.video_split(df,conf['split_seed']) if protocol=='video' else df
    tr.require(tr.csv_read(folder/'split.csv').equals(expected.astype(str)),'Frozen split mismatch')
    state = torch.load(folder/'last.pt',map_location='cpu',weights_only=True)
    tr.require(state['finished'] and conf['epochs']>1,'Training incomplete or pilot model')
    best = torch.load(folder/'full_best.pt',map_location='cpu',weights_only=True)
    tr.require(best['epoch']==state['best_epoch'] and best['labels']==conf['labels'] and best['mean']==conf['mean'] and best['std']==conf['std'],'Best checkpoint metadata mismatch')
    tr.require(set(best['model'])==set(state['best_state']) and all(torch.equal(v,state['best_state'][k]) for k,v in best['model'].items()),'Best checkpoint weights mismatch')
    model=tr.GRUClassifier(len(conf['labels'])); model.load_state_dict(best['model']); model.eval()
    baseline=read_json(folder/'test_metrics.json')
    tr.require(baseline['best_epoch']==best['epoch'],'Baseline epoch mismatch')
    return dict(conf=conf,df=expected,model=model,baseline=baseline,checkpoint=digest(folder/'full_best.pt'))


def choose(df, pilot):
    part = df[df.split.eq('validation' if pilot else 'test')]
    if pilot:
        # Deterministic small sample, not used to select stress levels.
        return part.sample(n=min(3,len(part)),random_state=2026).sort_values('video_id')
    return part.sort_values('video_id')


def get_feature(path, vid, condition, out, signature):
    folder=out/'cache'/condition; folder.mkdir(parents=True,exist_ok=True)
    file=folder/f'{vid}.npy'; stamp=folder/f'{vid}.json'
    if file.is_file() and stamp.is_file():
        try:
            meta=read_json(stamp); arr=np.load(file,allow_pickle=False)
            if meta['signature']==signature and meta['sha256']==digest(file) and ex.valid_array(arr):
                return arr, float(meta['extraction_seconds']), True
        except (OSError, ValueError, KeyError):
            pass
    start=time.perf_counter(); arr=extract_transformed(path,condition,vid,ex.sample_video); elapsed=time.perf_counter()-start
    tr.require(ex.valid_array(arr),f'Invalid stress array {vid}/{condition}')
    def save(tmp):
        with tmp.open('wb') as f: np.save(f,arr,allow_pickle=False)
    tr.atomic(file,save)
    tr.write_json(stamp,{'signature':signature,'sha256':digest(file),'extraction_seconds':elapsed})
    return arr,elapsed,False


def summarize(model_info, subset, arrays, original, condition, clean_preds=None):
    conf=model_info['conf']; labels=conf['labels']; lut={l:i for i,l in enumerate(labels)}
    y=np.array([lut[l] for l in subset.label],dtype=np.int64)
    x=np.stack([arrays[v] for v in subset.video_id]); normalized=tr.normalize(x,conf['mean'],conf['std'])
    preds,loss=tr.predict(model_info['model'],normalized,y)
    met=tr.metrics(y,preds,len(labels)); met.update(loss=loss,n=len(y),observed_classes=int(subset.label.nunique()),left_hand_rate=float(x[:,:,138].mean()),right_hand_rate=float(x[:,:,139].mean()),pose_rate=float(x[:,:,140].mean()))
    if condition=='clean':
        old=np.stack([original[v] for v in subset.video_id]); old_pred,old_loss=tr.predict(model_info['model'],tr.normalize(old,conf['mean'],conf['std']),y)
        met.update(original_accuracy=float((old_pred==y).mean()),original_macro_f1=tr.metrics(y,old_pred,len(labels))['macro_f1'],original_loss=old_loss,clean_prediction_agreement=float((old_pred==preds).mean()),clean_mean_abs_feature_difference=float(np.abs(old-x).mean()))
    if clean_preds is not None:
        met.update(clean_correct_to_wrong=int(np.sum((clean_preds==y)&(preds!=y))),clean_wrong_to_correct=int(np.sum((clean_preds!=y)&(preds==y))))
    rows=subset[['video_id','label','signer_id']].copy(); rows['predicted_label']=[labels[i] for i in preds]; rows['correct']=preds==y
    rows['left_hand_rate']=x[:,:,138].mean(1); rows['right_hand_rate']=x[:,:,139].mean(1); rows['pose_rate']=x[:,:,140].mean(1)
    return met,rows,preds


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path.cwd())
    parser.add_argument('--run',default='seed2026')
    parser.add_argument('--pilot',action='store_true')
    parser.add_argument('--threads',type=int,default=4)
    args=parser.parse_args(); tr.require(re.fullmatch(r'[A-Za-z0-9_-]+',args.run) is not None and args.threads>0,'Invalid run or thread count')
    root=args.root.resolve(); torch.set_num_threads(args.threads)
    import mediapipe as mp
    ex.mp=mp; ex.cv2=cv2; ex.np=np
    settings=read_json(root/Path(tr.REPORT).parent/'extraction_settings.json')
    for key,value in [('mediapipe',mp.__version__),('opencv',cv2.__version__),('numpy',np.__version__),('source_sha256',digest(Path(ex.__file__)))]:
        tr.require(settings[key]==value,f'Extraction {key} differs from original; restore environment before testing')
    df,x,fp=tr.data(root); original=dict(zip(df.video_id,x)); print('Verified original dataset:',fp,flush=True)
    models={p:load_run(root,p,args.run,df,fp) for p in ('video','signer')}
    subsets={p:choose(m['df'],args.pilot) for p,m in models.items()}
    union=sorted(set().union(*(set(s.video_id) for s in subsets.values())))
    byid=df.set_index('video_id'); paths={}; signatures={}; dataset=(root/'datasets/INCLUDE_Selected').resolve()
    for vid in union:
        r=byid.loc[vid]; path=(dataset/ex.clean_rel(r.video_path)).resolve(); tr.require(path.is_relative_to(dataset) and path.is_file(),f'Invalid video path {vid}')
        st=path.stat(); signature={'video_path':r.video_path,'size':st.st_size,'mtime_ns':st.st_mtime_ns}
        meta=read_json(root/Path(tr.REPORT).parent/'metadata'/f'{vid}.json')
        tr.require(meta['signature']==signature and meta['array_sha256']==digest(root/r.feature_path),f'Original video metadata or array changed: {vid}')
        paths[vid]=path; signatures[vid]=signature
    out=root/'outputs/research_95/environment'/args.run/('pilot_validation' if args.pilot else 'test')
    out.mkdir(parents=True,exist_ok=True)
    config={'dataset_sha256':fp,'script_sha256':digest(Path(__file__)),'extraction':settings,'conditions':CONDITIONS,'noise_seed':NOISE_SEED,'threads':args.threads,'pilot':args.pilot,'models':{p:{'checkpoint_sha256':m['checkpoint'],'video_ids':list(subsets[p].video_id)} for p,m in models.items()}}
    cf=out/'environment_config.json'
    if cf.exists(): tr.require(read_json(cf)==config,'Existing experiment settings differ; use separate output or restore settings')
    else: tr.write_json(cf,config)
    print(f'{"VALIDATION PILOT" if args.pilot else "FROZEN TEST"}: {len(union)} unique videos; {len(CONDITIONS)} conditions; cache resumes completed arrays.',flush=True)
    summary=[]; clean={}; extraction=[]; failures=[]
    for condition in CONDITIONS:
        arrays={}; failures=[]
        for i,vid in enumerate(union,1):
            try:
                a,seconds,cached=get_feature(paths[vid],vid,condition,out,signatures[vid]); arrays[vid]=a
                extraction.append(dict(condition=condition,video_id=vid,seconds=seconds,cached=cached,status='OK'))
            except Exception as err:
                failures.append(dict(condition=condition,video_id=vid,error=f'{type(err).__name__}: {err}'))
                print('FAILED',vid,condition,err,flush=True)
            if i==1 or i%20==0 or i==len(union): print(f'{condition}: {i}/{len(union)}; failed {len(failures)}',flush=True)
        tr.write_csv(out/'extraction_progress.csv',pd.DataFrame(extraction,columns=['condition','video_id','seconds','cached','status']))
        tr.write_csv(out/'failures.csv',pd.DataFrame(failures,columns=['condition','video_id','error']))
        tr.require(not failures,'Extraction failures present; no reduced-denominator metrics. Resume same command after resolving errors.')
        for p,m in models.items():
            met,rows,preds=summarize(m,subsets[p],arrays,original,condition,clean.get(p))
            if condition=='clean':
                clean[p]=preds
                if not args.pilot:
                    for key in ('accuracy','macro_f1','loss'):
                        tr.require(np.isclose(met['original_'+key],m['baseline'][key],rtol=1e-5,atol=1e-7),f'Original baseline mismatch {p}/{key}')
            baseline=next((z for z in summary if z['protocol']==p and z['condition']=='clean'),met)
            met['accuracy_drop_pp']=(baseline['accuracy']-met['accuracy'])*100
            met['macro_f1_drop_pp']=(baseline['macro_f1']-met['macro_f1'])*100
            summary.append(dict(protocol=p,condition=condition,**met))
            tr.write_csv(out/f'{p}_{condition}_predictions.csv',rows)
            groups=[]
            for sid,g in rows.groupby('signer_id'):
                lut={l:i for i,l in enumerate(m['conf']['labels'])}; gy=[lut[l] for l in g.label]; gp=[lut[l] for l in g.predicted_label]
                groups.append(dict(signer_id=sid,n=len(g),accuracy=float(g.correct.mean()),macro_f1_observed_classes=float(tr.f1_score(gy,gp,labels=np.unique(gy),average='macro',zero_division=0))))
            tr.write_csv(out/f'{p}_{condition}_per_signer.csv',pd.DataFrame(groups))
            print(f'{p} {condition}: accuracy={met["accuracy"]:.4f} macro_f1={met["macro_f1"]:.4f} n={met["n"]}',flush=True)
        tr.write_csv(out/'environment_metrics.csv',pd.DataFrame(summary))
    tr.write_json(out/'complete.json',{'conditions':list(CONDITIONS),'protocols':list(models),'rows':len(summary)})
    print('Complete:',out,flush=True)

if __name__=='__main__':
    main()
