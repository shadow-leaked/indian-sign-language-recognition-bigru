"""Expanded INCLUDE extraction for the manually annotated dataset.

Run from the ISL project root. The original 40-class outputs are read-only.
Uses the original project extraction algorithm, copied without changes.
"""
from pathlib import Path, PureWindowsPath
from collections import Counter
import argparse
import csv
import hashlib
import json
import os
import re
import sys
import time

FRAMES = 32
DIM = 141
POSE_IDS = (11, 12, 13, 14, 15, 16)
PARTITIONS = {"train", "validation", "test"}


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

def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def atomic_json(path, obj):
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


def write_csv(path, rows, fields):
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def clean_rel(value):
    parts = str(value).replace("\\", "/").split("/")
    if not parts or any(x in ("", ".", "..") or ":" in x for x in parts):
        raise ValueError(f"Unsafe relative path: {value!r}")
    return "/".join(parts)


def legacy_key(value):
    parts = str(value).replace("\\", "/").split("/")
    matches = [i for i, x in enumerate(parts) if x.casefold() == "include_selected"]
    if len(matches) != 1:
        return None
    try:
        return clean_rel("/".join(parts[matches[0]+1:])).casefold()
    except ValueError:
        return None


def locate_manifest(root, explicit=None):
    if explicit:
        return Path(explicit).resolve()
    candidates = [root / "experiments/signer_independent/signer_independent_split.csv",
                  root / "signer_independent_split.csv"]
    found = [x for x in candidates if x.is_file()]
    if not found:
        raise FileNotFoundError("Place signer_independent_split.csv in experiments/signer_independent/ or the project root.")
    if len(found) > 1 and found[0].read_bytes() != found[1].read_bytes():
        raise ValueError("Two different split CSVs found; specify --manifest explicitly.")
    return found[0]


def audit_manifest(root, manifest):
    rows = read_csv(manifest)
    required = {"video_id", "video_path", "category", "label", "signer_id", "status", "split"}
    if not rows or not required <= set(rows[0]):
        raise ValueError("Missing required split manifest columns.")
    dataset = (root / "datasets/INCLUDE_Selected").resolve()
    original = root / "signer_annotations.csv"
    if not original.is_file():
        raise FileNotFoundError("Original signer_annotations.csv must be in project root.")
    annotations = read_csv(original)
    def identity(r):
        return (r["video_id"], clean_rel(r["video_path"]), r["category"],
                r["label"], r["signer_id"], r["status"])
    if len(annotations) != len(rows) or sorted(map(identity, annotations)) != sorted(map(identity, rows)):
        raise ValueError("Split differs from original signer annotations. Stop and investigate.")
    ids, paths, signers, classes = set(), set(), {}, {}
    missing = []
    for row in rows:
        vid = row["video_id"]
        if not re.fullmatch(r"V[0-9]+", vid) or vid.casefold() in ids:
            raise ValueError(f"Invalid or duplicate video ID: {vid}")
        ids.add(vid.casefold())
        rel = clean_rel(row["video_path"])
        key = rel.casefold()
        if key in paths:
            raise ValueError(f"Duplicate video path: {rel}")
        paths.add(key)
        path = (dataset / rel).resolve()
        if not path.is_relative_to(dataset):
            raise ValueError(f"Path escapes dataset: {rel}")
        expected = "datasets/INCLUDE_Selected/" + rel
        if row.get("project_relative_path") and clean_rel(row["project_relative_path"]) != expected:
            raise ValueError(f"Project-relative path mismatch: {vid}")
        if not path.is_file():
            missing.append(rel)
        row["project_relative_path"] = expected
        row["_path"] = path
        if row["status"] != "assigned" or not row["signer_id"].strip() or row["split"] not in PARTITIONS or not row["label"].strip():
            raise ValueError(f"Invalid annotation/split: {vid}")
        signers.setdefault(row["signer_id"], set()).add(row["split"])
        classes.setdefault(row["split"], set()).add(row["label"])
    if missing:
        raise FileNotFoundError(f"{len(missing)} video paths missing. First: {missing[:5]}")
    if any(len(s) != 1 for s in signers.values()):
        raise ValueError("Signer overlap detected across partitions.")
    labels = {r["label"] for r in rows}
    if set(classes) != PARTITIONS or any(s != labels for s in classes.values()):
        raise ValueError("Not all partitions cover the same vocabulary.")
    if (len(rows), len(labels), len(signers)) != (1638, 95, 10):
        raise ValueError("Expected the reviewed 1,638-video, 95-class, 10-signer manifest; counts changed.")
    print(f"Verified {len(rows)} paths, {len(labels)} classes, {len(signers)} signer IDs.")
    for part in ("train", "validation", "test"):
        sub = [r for r in rows if r["split"] == part]
        print(f"  {part}: {len(sub)} videos, {len({r['signer_id'] for r in sub})} signers, "
              f"minimum {min(Counter(r['label'] for r in sub).values())} videos/class")
    return rows


def legacy_candidates(root, rows):
    base = root / "processed/landmarks/include_40class"
    old_manifest = base / "selected_videos.csv"
    report = base / "landmarks_v1/landmark_extraction_report.csv"
    features = report.parent / "features"
    if not old_manifest.is_file() or not report.is_file():
        print("Legacy manifest/report missing; no old features will be reused.")
        return {}
    old = read_csv(old_manifest)
    reports = read_csv(report)
    old_counts = Counter(legacy_key(r.get("video_path", "")) for r in old)
    report_counts = Counter(legacy_key(r.get("video_path", "")) for r in reports)
    by_key = {clean_rel(r["video_path"]).casefold(): r for r in rows}
    matched = {}
    for record in reports:
        try:
            idx = int(record["index"])
            if idx < 0 or idx >= len(old):
                continue
            orig = old[idx]
            key = legacy_key(record["video_path"])
            if not key or key not in by_key or old_counts[key] != 1 or report_counts[key] != 1:
                continue
            if key != legacy_key(orig["video_path"]) or record["label"] != orig["label"]:
                continue
            if record["status"] not in ("OK", "SKIPPED_VALID"):
                continue
            row = by_key[key]
            if record["label"] not in (row["label"], row.get("class_folder")):
                continue
            if orig.get("size_bytes") and int(orig["size_bytes"]) != row["_path"].stat().st_size:
                continue
            filename = PureWindowsPath(record["feature_path"]).name
            if filename != f"video_{idx:04d}.npy":
                continue
            file = features / filename
            if file.is_file():
                matched[row["video_id"]] = file
        except (KeyError, ValueError, OSError):
            continue
    return matched


def valid_array(x):
    return x.shape == (FRAMES, DIM) and x.dtype == np.float32 and np.isfinite(x).all() and np.isin(x[:, 138:141], [0, 1]).all()


def sha256_file(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def audit_content(rows, out):
    groups = {}
    for i, row in enumerate(rows, 1):
        digest = sha256_file(row["_path"])
        groups.setdefault(digest, []).append(row)
        if i % 100 == 0:
            print(f"Content hash audit: {i}/{len(rows)}", flush=True)
    duplicate_rows = []
    cross = 0
    for digest, group in groups.items():
        if len(group) < 2:
            continue
        splits = {r["split"] for r in group}
        if len(splits) > 1:
            cross += 1
        for row in group:
            duplicate_rows.append(dict(video_id=row["video_id"], video_path=row["video_path"],
                label=row["label"], signer_id=row["signer_id"], split=row["split"],
                sha256=digest, cross_partition=int(len(splits)>1)))
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out/"duplicate_content.csv", duplicate_rows,
              ["video_id","video_path","label","signer_id","split","sha256","cross_partition"])
    print(f"Exact duplicate groups: {sum(len(x)>1 for x in groups.values())}; cross-partition groups: {cross}")
    if cross:
        raise ValueError("Exact duplicate videos cross partitions. Resolve before training.")
    return


FIELDS = ["video_id","video_path","project_relative_path","category","label","signer_id","split",
          "feature_path","status","source","left_hand_rate","right_hand_rate","pose_rate","quality_flag","error"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--check", action="store_true", help="Read-only path/manifest audit; no extraction.")
    parser.add_argument("--audit-content", action="store_true", help="Hash every video for exact duplicate audit.")
    parser.add_argument("--reuse-legacy", action="store_true", help="Opt in to reuse of validated old arrays; legacy provenance is not cryptographically verified.")
    parser.add_argument("--limit", type=int, help="Process at most this many videos needing extraction or reuse.")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    root = args.root.resolve()
    manifest = locate_manifest(root, args.manifest)
    print("Split manifest:", manifest)
    rows = audit_manifest(root, manifest)
    out = root / "processed/landmarks/include_95class/landmarks_v1"
    candidates = legacy_candidates(root, rows)
    print(f"Legacy arrays eligible for local validation: {len(candidates)}")
    if args.audit_content:
        audit_content(rows, out)
        return
    if args.check:
        return
    global cv2, mp, np
    import cv2
    import mediapipe as mp
    import numpy as np
    if not hasattr(cv2, "VideoCapture") or not hasattr(mp, "solutions"):
        raise RuntimeError("Original training environment lacks OpenCV VideoCapture or MediaPipe solutions. Check .venv; do not use .venv-signer.")
    if mp.__version__ != "0.10.21":
        raise RuntimeError(f"Expected MediaPipe 0.10.21, found {mp.__version__}; do not mix extractor versions.")
    print(f"MediaPipe {mp.__version__}, OpenCV {cv2.__version__}, NumPy {np.__version__}")
    features = out / "features"
    meta = out / "metadata"
    features.mkdir(parents=True, exist_ok=True)
    meta.mkdir(parents=True, exist_ok=True)
    policy = "allow_legacy" if args.reuse_legacy else "fresh_only"
    fingerprint = {"extractor": "original_32x141_v1",
                   "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   "mediapipe": mp.__version__, "opencv": cv2.__version__, "numpy": np.__version__,
                   "policy": policy}
    settings = out / "extraction_settings.json"
    if settings.exists() and json.loads(settings.read_text(encoding="utf-8")) != fingerprint:
        raise ValueError("Existing output uses different extraction code, dependencies or reuse policy. Do not mix; use the same command/settings or move the expanded output to a backup directory.")
    if not settings.exists():
        atomic_json(settings, fingerprint)
    results = []
    pending = 0
    attempted = 0
    started = time.monotonic()
    report_path = out / "landmark_extraction_report.csv"
    def summarize(row, x, source):
        left = float(x[:,138].mean())
        right = float(x[:,139].mean())
        pose = float(x[:,140].mean())
        return dict(row, status="OK", source=source, left_hand_rate=round(left,4),
                    right_hand_rate=round(right,4), pose_rate=round(pose,4),
                    quality_flag="NO_HANDS" if left == 0 and right == 0 else ("NO_POSE" if pose == 0 else ""), error="")
    try:
        for i, row in enumerate(rows, 1):
            vid = row["video_id"]
            feature = features / f"{vid}.npy"
            stamp = meta / f"{vid}.json"
            stat = row["_path"].stat()
            signature = {"video_path": row["video_path"], "size": stat.st_size, "mtime_ns": stat.st_mtime_ns}
            base = dict(row, feature_path=feature.relative_to(root).as_posix())
            try:
                if stamp.is_file() and feature.is_file():
                    record = json.loads(stamp.read_text(encoding="utf-8"))
                    if record["signature"] == signature:
                        x = np.load(feature, allow_pickle=False)
                        if valid_array(x) and record["array_sha256"] == sha256_file(feature):
                            results.append(summarize(base, x, record["source"]))
                            continue
            except (ValueError, OSError, KeyError):
                pass
            if args.limit is not None and attempted >= args.limit:
                results.append(dict(base, status="PENDING", error=""))
                pending += 1
                continue
            attempted += 1
            try:
                x = None
                source = "fresh"
                if args.reuse_legacy and vid in candidates:
                    try:
                        candidate = np.load(candidates[vid], allow_pickle=False)
                        if valid_array(candidate):
                            x = candidate
                            source = "legacy"
                    except (ValueError, OSError):
                        pass
                if x is None:
                    x = extract_one(row["_path"])
                if not valid_array(x):
                    raise ValueError("Invalid 32x141 float32 landmark array.")
                tmp = feature.with_suffix(".tmp")
                with tmp.open("wb") as f:
                    np.save(f, x, allow_pickle=False)
                os.replace(tmp, feature)
                atomic_json(stamp, {"signature": signature, "source": source, "array_sha256": sha256_file(feature)})
                results.append(summarize(base, x, source))
            except Exception as exc:
                results.append(dict(base, status="FAILED", error=f"{type(exc).__name__}: {exc}"))
                print(f"FAILED {vid}: {exc}", flush=True)
            if attempted % 10 == 0 or attempted == 1:
                print(f"{i}/{len(rows)} | {dict(Counter(r['status'] for r in results))} | "
                      f"processed this run: {attempted} | elapsed {time.monotonic()-started:.0f}s", flush=True)
                write_csv(report_path, results, FIELDS)
    finally:
        write_csv(report_path, results, FIELDS)
        print("Report:", report_path)
    counts = Counter(r["status"] for r in results)
    print("STATUS:", dict(counts))
    print("SOURCE:", dict(Counter(r["source"] for r in results if r["status"] == "OK")))
    print("Quality flags:", dict(Counter(r["quality_flag"] for r in results if r.get("quality_flag"))))
    if counts["FAILED"]:
        print("Review failures in report; rerun the same command to retry.")
        return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\nInterrupted. Completed arrays and their metadata remain saved. Run the same command to resume.")
        sys.exit(130)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
