"""Resumable INCLUDE 40-class landmark extraction (MediaPipe 0.10.21).
Run from the project's activated Windows Python environment.
"""
from pathlib import Path
from collections import Counter
import csv
import os
import re
import time
import traceback
import cv2
import mediapipe as mp
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'processed' / 'landmarks' / 'include_40class'
MANIFEST = BASE / 'selected_videos.csv'
OUT = BASE / 'landmarks_v1'
FEATURES = OUT / 'features'
REPORT = OUT / 'landmark_extraction_report.csv'
FRAMES = 32
DIM = 141
POSE_IDS = (11, 12, 13, 14, 15, 16)
FEATURES.mkdir(parents=True, exist_ok=True)


def sample_video(path):
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError('OpenCV could not open video')
    try:
        count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if count <= 0:
            raise RuntimeError('Invalid frame count')
        positions = np.linspace(0, count - 1, FRAMES).astype(int)
        result = []
        for pos in positions:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(pos))
            ok, frame = cap.read()
            if not ok or frame is None:
                raise RuntimeError(f'Cannot decode frame {pos}')
            h, w = frame.shape[:2]
            new_w = 640
            new_h = max(1, round(h * new_w / w))
            frame = cv2.resize(frame, (new_w, new_h))
            result.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        return result
    finally:
        cap.release()


def extract_one(path):
    frames = sample_video(path)
    raw = np.zeros((FRAMES, DIM), dtype=np.float32)
    origins = np.full((FRAMES, 2), np.nan, dtype=np.float32)
    scales = np.full(FRAMES, np.nan, dtype=np.float32)
    with mp.solutions.holistic.Holistic(
        static_image_mode=False, model_complexity=1,
        smooth_landmarks=True, enable_segmentation=False,
        refine_face_landmarks=False,
        min_detection_confidence=0.5, min_tracking_confidence=0.5,
    ) as holistic:
        for t, rgb in enumerate(frames):
            rgb.flags.writeable = False
            r = holistic.process(rgb)
            if r.pose_landmarks is not None:
                p = r.pose_landmarks.landmark
                a, b = p[11], p[12]
                if a.visibility > 0.5 and b.visibility > 0.5:
                    xy_a = np.array([a.x, a.y], dtype=np.float32)
                    xy_b = np.array([b.x, b.y], dtype=np.float32)
                    distance = float(np.linalg.norm(xy_a - xy_b))
                    if distance > 0.02:
                        origins[t] = (xy_a + xy_b) / 2
                        scales[t] = distance
                        raw[t, 140] = 1
                for j, idx in enumerate(POSE_IDS):
                    landmark = p[idx]
                    if landmark.visibility > 0.5:
                        raw[t, 126 + 2*j:128 + 2*j] = (landmark.x, landmark.y)
            for hand_idx, hand in enumerate((r.left_hand_landmarks, r.right_hand_landmarks)):
                if hand is None:
                    continue
                raw[t, 138 + hand_idx] = 1
                for j, landmark in enumerate(hand.landmark):
                    offset = hand_idx * 63 + j * 3
                    raw[t, offset:offset+3] = (landmark.x, landmark.y, landmark.z)
    # Use one robust coordinate system for the entire clip, including missing-pose frames.
    valid = np.isfinite(scales)
    origin = np.median(origins[valid], axis=0) if valid.any() else np.array([0.5, 0.5], dtype=np.float32)
    scale = float(np.median(scales[valid])) if valid.any() else 1.0
    scale = max(scale, 0.02)
    for t in range(FRAMES):
        for hand_idx in (0, 1):
            if raw[t, 138 + hand_idx] == 0:
                continue
            block = raw[t, hand_idx*63:(hand_idx+1)*63].reshape(21, 3)
            block[:, :2] = (block[:, :2] - origin) / scale
            block[:, 2] /= scale
        if r_is_pose := (raw[t, 140] > 0):
            for j, idx in enumerate(POSE_IDS):
                # Unobserved pose points are left at zero; tracked pose points are normalized.
                if raw[t, 126+2*j] != 0 or raw[t, 127+2*j] != 0:
                    raw[t, 126+2*j:128+2*j] = (raw[t, 126+2*j:128+2*j] - origin) / scale
    if not np.isfinite(raw).all():
        raise RuntimeError('Non-finite landmark features')
    return raw


def read_manifest():
    with MANIFEST.open(encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    if not rows or not {'label', 'video_path'}.issubset(rows[0]):
        raise RuntimeError('Manifest missing required columns')
    return rows


def write_report(rows):
    temp = REPORT.with_suffix('.tmp')
    fields = ['index', 'label', 'video_path', 'feature_path', 'status', 'left_hand_rate', 'right_hand_rate', 'pose_rate', 'error']
    with temp.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    os.replace(temp, REPORT)


def main():
    rows = read_manifest()
    print('MediaPipe:', mp.__version__)
    print('Manifest:', MANIFEST)
    print('Videos:', len(rows), 'Classes:', len(set(r['label'] for r in rows)))
    print('Output:', OUT)
    print('Shape per video:', (FRAMES, DIM), flush=True)
    results = []
    start = time.time()
    for i, row in enumerate(rows):
        path = Path(row['video_path'])
        feature = FEATURES / f'video_{i:04d}.npy'
        status = 'OK'
        error = ''
        try:
            if feature.is_file():
                x = np.load(feature, allow_pickle=False)
                if x.shape == (FRAMES, DIM) and np.isfinite(x).all():
                    status = 'SKIPPED_VALID'
                else:
                    feature.unlink()
                    x = extract_one(path)
            else:
                x = extract_one(path)
            if status != 'SKIPPED_VALID':
                tmp = feature.with_suffix('.tmp')
                with tmp.open('wb') as f:
                    np.save(f, x, allow_pickle=False)
                os.replace(tmp, feature)
            left = float(x[:, 138].mean())
            right = float(x[:, 139].mean())
            pose = float(x[:, 140].mean())
        except Exception as exc:
            status = 'FAILED'
            error = f'{type(exc).__name__}: {exc}'
            left = right = pose = 0.0
        results.append(dict(index=i, label=row['label'], video_path=str(path),
                            feature_path=str(feature), status=status,
                            left_hand_rate=round(left, 4), right_hand_rate=round(right, 4),
                            pose_rate=round(pose, 4), error=error))
        write_report(results)
        if (i+1) % 10 == 0 or status == 'FAILED' or i+1 == len(rows):
            counts = Counter(r['status'] for r in results)
            print(f'{i+1}/{len(rows)} | {dict(counts)} | elapsed {time.time()-start:.0f}s', flush=True)
    counts = Counter(r['status'] for r in results)
    print('\nDONE:', dict(counts))
    print('Report:', REPORT)
    print('Features:', FEATURES)
    print('Original videos unchanged.')


if __name__ == '__main__':
    main()
