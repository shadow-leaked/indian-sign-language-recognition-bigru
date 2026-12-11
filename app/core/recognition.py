from pathlib import Path
from collections import deque
import argparse
import time
import cv2
import mediapipe as mp
import numpy as np
import torch
from torch import nn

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
