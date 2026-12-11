"""Evaluate the untouched INCLUDE test split using the original GRU architecture.
Run from the repository root: python src/evaluate.py
"""
from pathlib import Path
import csv
import json
import numpy as np
import pandas as pd
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'processed/landmarks/include_40class/landmarks_v1/landmark_extraction_report.csv'
OUT = ROOT / 'backup/previous_model/include_gru_v1'
RESULTS = OUT / 'test_evaluation'

class GRUClassifier(nn.Module):
    def __init__(self, classes=40):
        super().__init__()
        self.gru = nn.GRU(141, 96, num_layers=2, batch_first=True,
                          dropout=.15, bidirectional=True)
        self.head = nn.Sequential(nn.LayerNorm(192), nn.Linear(192, 96),
                                  nn.ReLU(), nn.Dropout(.15), nn.Linear(96, classes))

    def forward(self, x):
        z, _ = self.gru(x)
        return self.head(z.mean(dim=1))

def main():
    torch.set_num_threads(min(4, torch.get_num_threads()))
    for p in (REPORT, OUT / 'splits.csv', OUT / 'full_best.pt'):
        if not p.is_file():
            raise SystemExit(f'Required file missing: {p}')
    df = pd.read_csv(REPORT, encoding='utf-8-sig').sort_values('index').reset_index(drop=True)
    splits = pd.read_csv(OUT / 'splits.csv', encoding='utf-8-sig')
    if len(df) != len(splits) or not df.label.equals(splits.label):
        raise SystemExit('Split/report row or label mismatch. STOP; do not regenerate the split.')
    if not df.status.eq('OK').all():
        raise SystemExit('Some extracted videos are not OK.')
    test_indices = np.flatnonzero(splits['split'].eq('test').to_numpy())
    if len(test_indices) == 0:
        raise SystemExit('No test examples in splits.csv')

    ckpt = torch.load(OUT / 'full_best.pt', map_location='cpu', weights_only=True)
    if ckpt.get('mode') != 'full':
        raise SystemExit('Checkpoint is not a full-training checkpoint')
    labels = ckpt['labels']
    if sorted(df.label.unique().tolist()) != labels:
        raise SystemExit('Checkpoint class order differs from extraction report')
    mean, std = float(ckpt['mean']), float(ckpt['std'])
    if not np.isfinite([mean, std]).all() or std <= 0:
        raise SystemExit('Invalid checkpoint normalization parameters')
    model = GRUClassifier(len(labels))
    model.load_state_dict(ckpt['model'], strict=True)
    model.eval()
    lut = {name: i for i, name in enumerate(labels)}

    y_true, y_pred, confidences, rows = [], [], [], []
    with torch.inference_mode():
        for idx in test_indices:
            r = df.iloc[int(idx)]
            x = np.load(Path(r.feature_path), allow_pickle=False).astype(np.float32)
            if x.shape != (32, 141) or not np.isfinite(x).all():
                raise SystemExit(f'Invalid test features: {r.feature_path}')
            present = x[:, :138] != 0
            x[:, :138] = np.where(present, (x[:, :138] - mean) / std, 0)
            x = np.clip(x, -10, 10)
            logits = model(torch.from_numpy(x).unsqueeze(0))
            probs = torch.softmax(logits, dim=1).squeeze(0).numpy()
            pred = int(probs.argmax())
            actual = lut[r.label]
            y_true.append(actual)
            y_pred.append(pred)
            confidences.append(float(probs[pred]))
            rows.append({'dataset_index': int(r['index']), 'actual_label': r.label,
                         'predicted_label': labels[pred], 'correct': int(pred == actual),
                         'confidence': round(float(probs[pred]), 6),
                         'feature_path': str(r.feature_path)})

    y_true = np.asarray(y_true, dtype=int)
    y_pred = np.asarray(y_pred, dtype=int)
    n = len(labels)
    cm = np.zeros((n, n), dtype=int)
    for actual, predicted in zip(y_true, y_pred):
        cm[actual, predicted] += 1
    tp = np.diag(cm).astype(float)
    support = cm.sum(axis=1)
    predicted_count = cm.sum(axis=0)
    precision = np.divide(tp, predicted_count, out=np.zeros(n), where=predicted_count > 0)
    recall = np.divide(tp, support, out=np.zeros(n), where=support > 0)
    f1 = np.divide(2 * precision * recall, precision + recall,
                   out=np.zeros(n), where=(precision + recall) > 0)
    if (support == 0).any():
        raise SystemExit('A class has no test examples; macro scores would be misleading')
    accuracy = float((y_true == y_pred).mean())
    metrics = {'checkpoint': 'full_best.pt', 'best_validation_accuracy': float(ckpt['best_acc']),
               'best_epoch': int(ckpt['epoch']), 'test_samples': int(len(test_indices)),
               'classes': n, 'test_accuracy': accuracy,
               'macro_precision': float(precision.mean()),
               'macro_recall': float(recall.mean()),
               'macro_f1': float(f1.mean())}
    RESULTS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(RESULTS / 'test_predictions.csv', index=False)
    pd.DataFrame({'label': labels, 'support': support, 'correct': tp.astype(int),
                  'accuracy': recall, 'precision': precision, 'recall': recall,
                  'f1': f1}).to_csv(RESULTS / 'per_class_metrics.csv', index=False)
    pd.DataFrame(cm, index=labels, columns=labels).to_csv(RESULTS / 'confusion_matrix.csv', index_label='actual\\predicted')
    (RESULTS / 'test_metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
    print('\n========== HELD-OUT TEST RESULTS ==========')
    print('Checkpoint epoch:', metrics['best_epoch'])
    print('Test examples:', metrics['test_samples'])
    print('Classes:', n)
    print(f'Test accuracy: {accuracy:.2%}')
    print(f'Macro precision: {metrics["macro_precision"]:.4f}')
    print(f'Macro recall:    {metrics["macro_recall"]:.4f}')
    print(f'Macro F1:        {metrics["macro_f1"]:.4f}')
    print('Results saved to:', RESULTS)
    print('\nLowest-accuracy classes:')
    per_class = pd.DataFrame({'label': labels, 'support': support, 'accuracy': recall})
    print(per_class.sort_values(['accuracy', 'label']).head(10).to_string(index=False))
    print('\nNOTE: This is a video-level held-out split, not a verified signer-disjoint evaluation.')

if __name__ == '__main__':
    main()
