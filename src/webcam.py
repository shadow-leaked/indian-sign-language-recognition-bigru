"""INCLUDE GRU webcam demo. Python 3.12 / MediaPipe 0.10.21 / CPU.
SPACE starts/stops a sign recording (recommended); L toggles experimental rolling live mode.
Q exits; R clears the prediction. Uses training-identical feature extraction.
"""
from pathlib import Path
from collections import deque
import argparse
import time
import cv2
import mediapipe as mp
import numpy as np
import torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
CKPT = ROOT / 'backup/previous_model/include_gru_v1/full_best.pt'
POSE_IDS = (11, 12, 13, 14, 15, 16)
FRAMES = 32

class GRUClassifier(nn.Module):
    def __init__(self, classes=40):
        super().__init__()
        self.gru = nn.GRU(141, 96, num_layers=2, batch_first=True, dropout=.15, bidirectional=True)
        self.head = nn.Sequential(nn.LayerNorm(192), nn.Linear(192, 96), nn.ReLU(), nn.Dropout(.15), nn.Linear(96, classes))
    def forward(self, x):
        z, _ = self.gru(x)
        return self.head(z.mean(dim=1))

def feature_sequence(frames, holistic):
    """Exact feature layout and clip-wide median shoulder normalisation from extraction script."""
    raw = np.zeros((FRAMES, 141), dtype=np.float32)
    origins = np.full((FRAMES, 2), np.nan, dtype=np.float32)
    scales = np.full(FRAMES, np.nan, dtype=np.float32)
    for t, frame in enumerate(frames):
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(cv2.resize(frame, (640, max(1, round(h * 640 / w)))), cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        r = holistic.process(rgb)
        if r.pose_landmarks is not None:
            p = r.pose_landmarks.landmark
            a, b = p[11], p[12]
            if a.visibility > .5 and b.visibility > .5:
                aa = np.array([a.x, a.y], dtype=np.float32)
                bb = np.array([b.x, b.y], dtype=np.float32)
                distance = float(np.linalg.norm(aa - bb))
                if distance > .02:
                    origins[t] = (aa + bb) / 2
                    scales[t] = distance
                    raw[t, 140] = 1
            for j, idx in enumerate(POSE_IDS):
                landmark = p[idx]
                if landmark.visibility > .5:
                    raw[t, 126+2*j:128+2*j] = (landmark.x, landmark.y)
        for hand_idx, hand in enumerate((r.left_hand_landmarks, r.right_hand_landmarks)):
            if hand is None:
                continue
            raw[t, 138+hand_idx] = 1
            for j, landmark in enumerate(hand.landmark):
                offset = hand_idx*63+j*3
                raw[t, offset:offset+3] = (landmark.x, landmark.y, landmark.z)
    valid = np.isfinite(scales)
    origin = np.median(origins[valid], axis=0) if valid.any() else np.array([.5, .5], dtype=np.float32)
    scale = max(float(np.median(scales[valid])) if valid.any() else 1., .02)
    for t in range(FRAMES):
        for hand_idx in (0, 1):
            if raw[t, 138+hand_idx] == 0:
                continue
            block = raw[t, hand_idx*63:(hand_idx+1)*63].reshape(21, 3)
            block[:, :2] = (block[:, :2]-origin)/scale
            block[:, 2] /= scale
        if raw[t, 140] > 0:
            for j in range(len(POSE_IDS)):
                if raw[t, 126+2*j] != 0 or raw[t, 127+2*j] != 0:
                    raw[t, 126+2*j:128+2*j] = (raw[t, 126+2*j:128+2*j]-origin)/scale
    return raw

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--camera', type=int, default=0)
    parser.add_argument('--threshold', type=float, default=.75)
    parser.add_argument('--max-seconds', type=float, default=8.)
    args = parser.parse_args()
    if not 0 <= args.threshold <= 1:
        parser.error('--threshold must be between 0 and 1')
    torch.set_num_threads(min(4, torch.get_num_threads()))
    if not CKPT.is_file():
        raise SystemExit(f'Missing model checkpoint: {CKPT}')
    checkpoint = torch.load(CKPT, map_location='cpu', weights_only=True)
    labels = checkpoint['labels']
    model = GRUClassifier(len(labels))
    model.load_state_dict(checkpoint['model'])
    model.eval()
    mean, std = float(checkpoint['mean']), float(checkpoint['std'])
    cap = cv2.VideoCapture(args.camera, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise SystemExit(f'Cannot open webcam {args.camera}; try --camera 1')
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    recording = False
    recorded = []
    started = 0.
    prediction = 'No prediction yet'
    detail = ''
    live = False
    rolling = deque(maxlen=32)
    last_live = 0.
    try:
        with mp.solutions.holistic.Holistic(
            static_image_mode=False, model_complexity=1, smooth_landmarks=True,
            enable_segmentation=False, refine_face_landmarks=False,
            min_detection_confidence=.5, min_tracking_confidence=.5,
        ) as holistic:
            def predict(clip):
                nonlocal prediction, detail
                indices = np.linspace(0, len(clip)-1, FRAMES).astype(int)
                selected = [clip[int(i)] for i in indices]
                holistic.reset()  # Match independent-video extraction.
                x = feature_sequence(selected, holistic)
                hand_presence = float(np.maximum(x[:,138], x[:,139]).mean())
                if hand_presence < .25:
                    prediction = 'Insufficient hand detection'
                    detail = f'Hand visibility: {hand_presence:.0%}'
                    return
                present = x[:, :138] != 0
                x[:, :138] = np.where(present, (x[:, :138]-mean)/std, 0)
                x = np.clip(x, -10, 10)
                with torch.inference_mode():
                    scores = torch.softmax(model(torch.from_numpy(x[None].astype(np.float32))), dim=1)[0]
                score, index = torch.max(scores, 0)
                confidence = float(score)
                label = labels[int(index)]
                prediction = label if confidence >= args.threshold else 'Uncertain / unrecognised'
                detail = f'Top guess: {label} ({confidence:.1%}); not calibrated'
            while True:
                ok, frame = cap.read()
                if not ok:
                    print('Webcam frame capture failed')
                    break
                now = time.monotonic()
                if recording:
                    recorded.append(frame.copy())
                    if now-started >= args.max_seconds:
                        recording = False
                        print(f'Processing {len(recorded)} frames ...', flush=True)
                        predict(recorded)
                        recorded.clear()
                        print(prediction, detail, flush=True)
                if live and not recording:
                    rolling.append(frame.copy())
                    if len(rolling) == 32 and now-last_live >= 1.0:
                        last_live = now
                        predict(list(rolling))
                display = frame.copy()
                lines = [f'Mode: {"LIVE (experimental)" if live else "RECORD SIGN"}',
                         'SPACE start/stop | L live toggle | R reset | Q quit',
                         f'Status: {"Recording..." if recording else "Ready"}',
                         f'Result: {prediction}', detail]
                for i, line in enumerate(lines):
                    cv2.putText(display, line[:85], (12, 28+31*i), cv2.FONT_HERSHEY_SIMPLEX,
                                .56, (0, 255, 255) if i == 3 else (255, 255, 255), 2, cv2.LINE_AA)
                cv2.imshow('INCLUDE - GRU ISL Recognition', display)
                key = cv2.waitKey(1) & 0xFF
                if key in (ord('q'), 27):
                    break
                if key == ord('r'):
                    prediction, detail = 'No prediction yet', ''
                    recorded.clear()
                    rolling.clear()
                    recording = False
                if key == ord('l'):
                    live = not live
                    recording = False
                    recorded.clear()
                    rolling.clear()
                    prediction, detail = 'No prediction yet', ''
                if key == 32 and not live:
                    if not recording:
                        recording = True
                        recorded = []
                        started = time.monotonic()
                        prediction, detail = 'Recording...', ''
                    else:
                        recording = False
                        if len(recorded) < 2:
                            prediction, detail = 'Recording too short', ''
                        else:
                            print(f'Processing {len(recorded)} frames ...', flush=True)
                            predict(recorded)
                            print(prediction, detail, flush=True)
                        recorded.clear()
    finally:
        cap.release()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    main()
