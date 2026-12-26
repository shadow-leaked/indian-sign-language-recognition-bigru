# Research methodology

[← Project overview](PROJECT_PROGRESS.md) · [Results →](RESULTS.md)

**Snapshot: 26 December 2026.** Implementation details are grounded in the supplied scripts, manifests, reports and configuration files. The experiments concern isolated words, not sentence-level interpretation.

## 1. Experimental questions

| Question | Comparison | Evidence |
|---|---|---|
| How much does signer separation change measured performance? | Video-level vs signer-disjoint BiGRU | Three seeds; matched per-class partition sizes |
| How sensitive is recognition to recording degradation? | Clean vs five perturbed versions of the same clips within each protocol | Seed 2026 frozen baseline checkpoints |
| Can feature engineering help unseen-signer recognition? | Original vs control, handshape, motion, robust | Seed 2026 validation ablation; three seeds for motion and robust |
| Can the improved system operate in real time? | End-to-end webcam and inference latency measurements | Pending |

## 2. Dataset, annotation and partitions

The selected INCLUDE inventory contains 1,638 clips and 95 unique labels. Signer Studio created stable video IDs, manually assigned signer IDs, preserved references and exported a CSV. All records are assigned. SHA-256 content auditing found zero exact duplicate groups and zero cross-partition exact duplicate groups. Training preflight checked 1,638 finite float32 arrays of shape `(32, 141)` and the manifest consistency.

![Dataset categories](assets/dataset_categories.png)

![Signer grouping](assets/signer_split.png)

| Protocol | Training | Validation | Test | Signer overlap |
|---|---:|---:|---:|---|
| Video-level | 1,043 | 293 | 302 | All 10 IDs occur across partitions |
| Signer-independent | 1,043 | 293 | 302 | None by assigned ID |

Every class occurs in each partition; minimum class counts are 8, 3 and 3 respectively. The baseline video-level split is stratified to match the signer-disjoint per-class counts and fixes split seed 2026 while varying training seeds. The test sets share 52 clips (not identical). No participant identity beyond anonymous IDs is needed for the public report.

## 3. Landmark representation

`extract_landmarks_95.py` uses the original MediaPipe Holistic extraction algorithm: select 32 frames at evenly spaced positions across a video; obtain hand and selected upper-body landmarks; normalize with clip-level shoulder-centred/body-scale coordinates; use zero values and presence indicators for missing groups. The three presence flags distinguish left hand, right hand and pose detection. Coordinates and masks must remain consistent during training and inference.

| Feature group | Dimensions per frame |
|---|---:|
| Left hand (21 × xyz) | 63 |
| Right hand (21 × xyz) | 63 |
| Pose (six landmarks: shoulders, elbows, wrists × xy) | 12 |
| Left, right and pose presence flags | 3 |
| **Total** | **141** |

```mermaid
flowchart LR
    V[Video] --> S[32 sampled frames]
    S --> M[MediaPipe Holistic]
    M --> H[126 hand coordinates]
    M --> P[12 pose coordinates]
    M --> F[3 presence flags]
    H --> C[Clip normalization and concatenation]
    P --> C
    F --> C
    C --> X[32 x 141 array]
```

Extraction was fresh for all 1,638 videos, not a mix of legacy and new arrays. Reported mean detection rates were about 82.44% left hand, 70.68% right hand and 99.88% pose. A missing hand can be normal in a one-handed sign; it is not automatically an extraction failure. Zero quality flags means no flags under the implemented criteria, not perfect tracking.

## 4. Baseline BiGRU training

```mermaid
flowchart TD
    A[32 x 141 sequence] --> B[Training-only standardization]
    B --> C[Bidirectional GRU layer 1]
    C --> D[Bidirectional GRU layer 2]
    D --> E[Mean over 32 time steps: 192 features]
    E --> F[LayerNorm and Linear 192 to 96]
    F --> G[ReLU and Dropout]
    G --> H[Linear 96 to 95 logits]
    H --> I[Predicted isolated word]
```

| Hyperparameter | Configuration |
|---|---|
| Hidden size | 96 per direction; 2 bidirectional layers |
| Dropout | 0.15 |
| Batch size | 8 |
| Optimizer | AdamW; learning rate 0.001; weight decay 0.0001 |
| Loss | Cross-entropy |
| Scheduler | ReduceLROnPlateau on validation macro-F1 |
| Gradient clipping | 1.0 |
| Maximum epochs / early stopping | 100 / 15 stale epochs |
| Training seeds | 2026, 2027, 2028 |
| Selection criterion | Highest validation macro-F1 |
| Device | CPU |

The baseline standardizes coordinate values using training-only statistics, preserving zero-coded missing values and clipping transformed features. Mild spatial scaling and coordinate jitter are training-only. Checkpoints preserve the best validation model and latest optimizer/scheduler state. No test metrics are used to select the original baseline checkpoints.

## 5. Environmental evaluation

```mermaid
flowchart TD
    A[Held-out video] --> B[Decode and sample frames]
    B --> C{Fixed image condition}
    C --> D[Clean or perturbed pixels]
    D --> E[Fresh MediaPipe extraction]
    E --> F[Original training normalization]
    F --> G[Frozen BiGRU]
    G --> H[Prediction and metrics]
    E --> I[Hand and pose detection rates]
```

| Condition | Exact setting |
|---|---|
| Clean | Unmodified decoded frames |
| Low brightness | Pixel gain 0.5 |
| High brightness | Pixel gain 1.4 |
| Gaussian blur | Kernel 13 × 13, sigma 2.0 |
| Low resolution | Downsample at scale 0.25, then upscale |
| Gaussian noise | Standard deviation 12 pixel intensity units, deterministic seed 2026 |

Each baseline was evaluated on its own 302 test videos in all six conditions. This yields 3,624 video-condition-model evaluations (552 distinct test videos across both protocols). Within a protocol, changes are paired on identical videos. Both freshly extracted clean controls matched the original feature arrays and predictions. No weights were retrained for this evaluation. Only seed 2026 was used for this environmental experiment.

## 6. Improved feature engineering and ablation

The original coordinates already incorporate body-centred normalization. The improved pipeline retains those coordinates and adds features rather than claiming to introduce shoulder normalization for the first time.

```mermaid
flowchart TD
    X[32 x 141 raw features] --> P[Presence-aware coordinate statistics]
    P --> R[138 original coordinates]
    P --> H[120 wrist-relative hand-shape features]
    P --> M[138 temporal differences]
    X --> F[3 presence flags]
    R --> K[Concatenate]
    H --> K
    M --> K
    F --> K
    K --> G[32 x 399 representation]
    G --> B[Two-layer BiGRU]
    B --> O[95 logits]
```

- **Presence-aware normalization:** fit per-feature mean and standard deviation using only detected training coordinates. Missing coordinates remain zero after normalization, and presence flags remain explicit. Constant/unobserved channels use unit scale.
- **Hand shape:** for each hand subtract wrist coordinates from the other 20 landmarks, then divide by wrist-to-middle-finger-base distance (lower bound 0.05). Retain original body-relative coordinates so location is not discarded. Two hands × 20 points × 3 dimensions = 120 extra features.
- **Motion:** 138 first differences between successive sampled frames; only compute when the corresponding group is present in both frames. This is displacement per sampled step, not physical velocity in metres/second. First-frame differences are zero.
- **Robust augmentation:** mild scaling/jitter as for all improved variants; probability 0.5 of monotone endpoint-preserving temporal resampling; per-hand probability 0.35 of a contiguous 1–6 frame dropout with corresponding presence flags cleared. Applied only during training.

| Variant | Input dimension | Parameters | Run scope |
|---|---:|---:|---|
| `control` | 141 | 332,831 | seed 2026 validation |
| `handshape` | 261 | 401,951 | seed 2026 validation |
| `motion` | 399 | 481,439 | 3 seeds validation |
| `robust` | 399 | 481,439 | 3 seeds validation |

All four use the same original signer-independent training and validation groups, the same GRU width and depth, and comparable hyperparameters. The extra dimensions increase model capacity, so the feature ablation does not isolate feature quality from parameter-count effects. Motion vs robust has equal parameter counts, making the augmentation contrast more controlled. Test predictions are intentionally disabled in `train_robust_95.py` during development.

## 7. Metrics and scientific safeguards

Accuracy = correct predictions / total examples. Precision = TP/(TP+FP); recall = TP/(TP+FN); F1 = harmonic mean of precision and recall. Macro-F1 is the arithmetic mean of class-level F1 across all 95 classes for the overall evaluations. Per-signer F1 is reported over the signer's observed classes, so direct comparisons need care. Sample SD across seeds uses denominator n−1. A difference of 40 percentage points is not a 40% relative decrease.

Limitations: manually grouped signer IDs; one signer-disjoint partition; uneven signer sample counts and vocabulary; few examples per sign; distinct test videos across protocols; one environmental severity per condition and one seed; no independent external participants; validation model selection uses two signers. The baseline test has already been inspected, so any later evaluation on that same test set must be described as follow-up, not a newly untouched confirmatory benchmark.

See [measured results](RESULTS.md) and [next-stage evaluation plan](ROADMAP.md).
