# Software implementation and reproducibility guide

[← Project overview](PROJECT_PROGRESS.md) · [Methodology](METHODOLOGY.md) · [Results](RESULTS.md)

## 1. System components

```mermaid
flowchart LR
    A[Signer Studio] --> B[Signer annotations CSV]
    B --> C[Split manifest]
    C --> D[Landmark extractor]
    D --> E[Baseline trainer]
    E --> F[Environmental evaluator]
    D --> G[Robust trainer]
    G -. future .-> H[Real-time prototype]
    E --> I[Reports and logs]
    F --> I
    G --> I
```

| Component | Role | Status |
|---|---|---|
| Signer Studio V5.8 patch | Manual signer grouping and metadata | Built and used; 1,638 annotations exported |
| `extract_landmarks_95.py` | Full dataset feature extraction and validation | Completed |
| `train_bigru_95.py` | Matched baseline protocols, training and evaluation | Completed, 3 seeds each |
| `evaluate_environment_95.py` | Frozen-model synthetic stress test | Completed, seed 2026 |
| `train_robust_95.py` | Presence-aware features, motion, training augmentation | Completed validation phase |
| `run_logged.py` | Timestamped stdout/stderr logs and exit codes | Implemented |
| Violet Voice | Original webcam prototype and optional speech output | Original implementation retained; new model integration pending |

## 2. Signer Studio: manual data preparation interface

Signer Studio is an offline Python desktop tool built using Tkinter, OpenCV, Pillow and SQLite. It was developed because signer-independent evaluation requires signer metadata that can be consistently associated with each video. The annotator reviews video clips, selects or registers an anonymous signer ID and saves the assignment. The reference gallery assists manual review; optional comparison functionality is advisory, not an independent proof of identity. No automatic similarity-based assignment is relied on as ground truth.

![Main annotation workspace](assets/studio_workspace.png)

*V5.7 synthetic demonstration: video queue, player, selection gallery and assignment area. These are earlier captured interface screenshots; V5.8 added a keyboard event fix but was not photographed for this report.*

| Feature group | Function |
|---|---|
| Dataset browser | Recursive inventory, search, status filters and queue navigation |
| Playback | Video seeking, looping, playback speed and frame review |
| Signer gallery | Grid/list switch, thumbnails, counts, scrolling and selection highlighting |
| Annotation | Stable anonymous IDs, manual registration, assignment, uncertainty, corrections |
| Registry management | Merge/retire IDs, replace references, review comparisons |
| Keyboard shortcuts | Persistent custom signer keys; select first, confirm separately using Enter |
| Persistence | SQLite auto-save, audit history, backup and CSV export |
| Reload and recovery | Source-change detection, Ctrl+R, verified pre-reload backups |
| Notification management | Inline error banner, repeat-key and re-entry guards |

### Registration and keyboard workflow

![Crop registration demo](assets/studio_registration.png)

![Custom signer shortcut editor](assets/studio_shortcut.png)

The annotator can register a reference, select an existing signer by custom key, inspect the chosen card, then explicitly confirm the video assignment. Key conflicts are reviewed rather than silently overwritten. Search-field typing is protected from assignment shortcuts. V5.8 addressed key interception and repeat guards while retaining Enter confirmation. Windows-specific behaviour may differ from the development test environment.

### Registry management and notifications

![Merge confirmation demo](assets/studio_merge.png)

![Reference review demo](assets/studio_comparison.png)

![Non-blocking notification demo](assets/studio_notification.png)

Merging moves existing assignments to the retained anonymous ID; deleting or retiring a signer returns affected assignments for review. Original videos are not deleted by these operations. Reference comparison is intended as a review aid, and its thresholds were not calibrated on this dataset. The reported annotation completion is a metadata consistency result, not a face-matching accuracy claim.

```mermaid
flowchart TD
    A[Ctrl+R reload] --> B[Validate source]
    B --> C[Create SQLite snapshot]
    C --> D{Integrity checks pass?}
    D -->|Yes| E[Relaunch and restore workspace]
    D -->|No| F[Keep current app running]
```

The annotation database and original reference images should remain local. A dedicated Signer Studio repository was proposed and packaged previously; this report does not assert it has been publicly published. Synthetic screenshots are used for public-facing documentation.

## 3. Research project structure

Representative paths from the supplied scripts and outputs (not a complete file-system inventory):

```text
indian-sign-language-recognition-bigru/
├── signer_annotations.csv
├── datasets/INCLUDE_Selected/         # local videos
├── tools/Signer_Studio_v5/             # annotation application
├── annotations_v4/                    # local database and backups
├── src/
│   ├── extract_landmarks.py           # original 40-class path
│   ├── train_optimized.py             # original baseline
│   ├── extract_landmarks_95.py
│   ├── train_bigru_95.py
│   ├── evaluate_environment_95.py
│   └── train_robust_95.py
├── run_logged.py
├── experiments/signer_independent/
│   └── signer_independent_split.csv
├── processed/landmarks/
│   ├── include_40class/
│   └── include_95class/landmarks_v1/
│       ├── features/
│       ├── metadata/
│       ├── landmark_extraction_report.csv
│       ├── duplicate_content.csv
│       └── extraction_settings.json
├── outputs/
│   ├── research_95/{video,signer}/seed2026/
│   ├── research_95/{video,signer}/seed2027/
│   ├── research_95/{video,signer}/seed2028/
│   ├── research_95/environment/seed2026/test/
│   └── research_95_robust/validation/{variant}/{run}/
├── logs/
└── docs/research/                     # this documentation bundle
```

## 4. Environment used for the actual experiments

| Dependency | Recorded version |
|---|---|
| MediaPipe | 0.10.21 |
| OpenCV | 5.1.0 |
| NumPy | 2.5.5 |
| PyTorch | 2.14.1+cpu |
| Pandas | 2.2.3 |
| Scikit-learn | 1.9.1 |

These versions are transcribed from the user's extraction settings and dependency-check log, not independently verified against package indexes. They differ from the original requirements file; keep the working environment intact and capture a local `pip freeze` for reproducibility. Use `.venv` for research training and `.venv-signer` for the annotation application. Do not switch packages in the middle of a completed experiment.

## 5. Reproduce the research workflow

**For reference only: the baseline and current validation runs are already complete. Do not rerun or overwrite them just to follow this guide.** All commands run from the original project root in PowerShell, assuming the scripts, split manifest and local dataset are in place.

```powershell
# Validate the existing manifest and arrays (read-only checks).
.\.venv\Scripts\python.exe .\run_logged.py .\src\extract_landmarks_95.py --check
.\.venv\Scripts\python.exe .\run_logged.py .\src\train_bigru_95.py check
```

For a fresh reproduction in a separate workspace, the following documents the original extraction policy:

```powershell
.\.venv\Scripts\python.exe .\run_logged.py .\src\extract_landmarks_95.py --audit-content
.\.venv\Scripts\python.exe .\run_logged.py .\src\extract_landmarks_95.py --limit 10
.\.venv\Scripts\python.exe .\run_logged.py .\src\extract_landmarks_95.py
```

Use fresh-only extraction consistently. The extractor checks the source fingerprint, dependencies and reuse policy before resuming. `--reuse-legacy` is incompatible with an existing fresh-only output. A stopped extraction can resume with the same command and settings.

Baseline reproduction (fresh workspace or unique run names):

```powershell
foreach ($seed in 2026,2027,2028) {
    foreach ($protocol in 'video','signer') {
        .\.venv\Scripts\python.exe .\run_logged.py .\src\train_bigru_95.py train --protocol $protocol --run "seed$seed" --seed $seed --split-seed 2026
        if ($LASTEXITCODE -ne 0) { throw "Training failed" }
        .\.venv\Scripts\python.exe .\run_logged.py .\src\train_bigru_95.py evaluate --protocol $protocol --run "seed$seed" --seed $seed --split-seed 2026
        if ($LASTEXITCODE -ne 0) { throw "Evaluation failed" }
    }
}
```

Environmental baseline (uses seed2026 checkpoints; existing results may be skipped/reused):

```powershell
.\.venv\Scripts\python.exe .\run_logged.py .\src\evaluate_environment_95.py --pilot
.\.venv\Scripts\python.exe .\run_logged.py .\src\evaluate_environment_95.py
```

Improved validation experiments (fresh workspace or unique run names):

```powershell
.\.venv\Scripts\python.exe .\run_logged.py .\src\train_robust_95.py check
foreach ($variant in 'control','handshape','motion','robust') {
    .\.venv\Scripts\python.exe .\run_logged.py .\src\train_robust_95.py train --variant $variant --run seed2026 --seed 2026
    if ($LASTEXITCODE -ne 0) { throw "Training failed" }
}
foreach ($seed in 2027,2028) {
    foreach ($variant in 'motion','robust') {
        .\.venv\Scripts\python.exe .\run_logged.py .\src\train_robust_95.py train --variant $variant --run "seed$seed" --seed $seed
        if ($LASTEXITCODE -ne 0) { throw "Training failed" }
    }
}
```

Interrupted training can resume with `--resume` and matching configuration. A completed baseline rejects resume intentionally; a completed improved run may republish validation reports. Do not treat those expected protections as model errors. Test evaluation is not available in the improved trainer; a separate evaluation implementation and frozen protocol are required.

## 6. Outputs, backups and publication

Each baseline run contains `config.json`, `split.csv`, `history.csv`, best/latest checkpoints, test metrics, predictions, classification report, confusion matrix and per-signer report. Improved runs publish corresponding validation-only metrics and predictions. Environment runs retain conditions, model hashes, progress, failures and completion status. `run_logged.py` captures command, output, errors, start/end time and exit status in `logs/`.

Preserve completed outputs and checkpoints. Do not publish raw dataset videos, private face thumbnails, annotation databases, absolute local paths or backups without checking consent and dataset terms. This documentation bundle contains aggregate CSV summaries and synthetic-demo screenshots only. Review repository licensing and dataset redistribution permissions separately. Do not interpret the existence of an exported summary as a license to redistribute source videos.

See [roadmap](ROADMAP.md) for the next steps.
