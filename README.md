<div align="center">

<img src="app/assets/branding/isl.png" width="180" alt="ISL Recognition monogram">

# ISL Recognition

**Real-time Indian Sign Language recognition using MediaPipe and optimized BiGRU**

![Build](https://img.shields.io/badge/version-2.0.0--alpha.2-7C3AED?style=for-the-badge)
![Edition](https://img.shields.io/badge/edition-Violet%20Voice-312E81?style=for-the-badge)
![Platform](https://img.shields.io/badge/platform-Windows%20x64-2563EB?style=for-the-badge)
![Speech](https://img.shields.io/badge/voice-offline-047857?style=for-the-badge)
![License](https://img.shields.io/badge/source-MIT-64748B?style=for-the-badge)

**Aribam Aditya Sharma · Developer and publisher**

[Quick start](#quick-start) · [Features](#application-workspace) · [Performance](#research-performance) · [Architecture](#architecture) · [Documentation](#documentation)

[**95-class research**](#expanded-95-class-research) · [Research results](docs/research/RESULTS.md) · [Research startup](#95-class-research-startup-existing-local-research-checkout)

</div>

## Overview

A local, CPU-based research prototype that classifies **40 isolated Indian Sign Language signs** from webcam video and converts accepted predictions to text and optional English speech. It uses a hand/upper-body landmark sequence with an optimized bidirectional GRU. Experimental rolling recognition classifies successive windows, not grammatical sentences. The application is not a general ISL translator or a replacement for an interpreter.

| 40 classes | 800 video clips | 90.52% validation accuracy | 87.93% held-out test accuracy |
| :---: | :---: | :---: | :---: |
| Five vocabulary groups | 32 frames × 141 features | Macro F1 90.60% | Macro F1 85.51% |

### Research extension — 95 isolated signs

The original 40-class Violet Voice application remains part of the project. The subsequent MCA research extends the vocabulary to 95 isolated signs and investigates signer and environmental distribution shifts using a separate experimental protocol.

| Original application | Expanded research |
| :--- | :--- |
| 40 signs / 800 selected clips | 95 signs / 1,638 selected clips |
| Optimized BiGRU, 141 features | Robust BiGRU, 399 features |
| Video-level split; 87.93% test accuracy | Signer-disjoint test; 58.17% mean accuracy over three seeds |
| Original public alpha release | Local research integration; no new packaged release declared |

These are different datasets and evaluation protocols, not a direct head-to-head comparison. See [expanded research results](#expanded-95-class-research) for the matched 95-class experiments.

## Current build — Violet Voice

**2.0.0-alpha.2** · Alpha development snapshot · Midnight Violet theme

| Added or improved | Behaviour |
|---|---|
| Voice output switch | ON speaks accepted new predictions; OFF mutes and stops playback immediately when the engine responds. Starts OFF each session. |
| Offline speech | Local Qt TextToSpeech with Windows SAPI; voice selection, speed and volume; replay and stop controls. No speech API or microphone needed. |
| Consistent version | App title, sidebar, About and Updates show the same version and release name. |
| Correction picker | Searchable, alphabetically sorted choices grouped by sign category. |
| Existing functionality | Recognition, consent-based feedback, research reporting, review and model candidate management remain available. |

The build changes presentation and speech handling, not model weights or data. The new UI requires Windows functional validation.

### Subsequent research integration (December 2026)

The table above describes the original `v2.0.0-alpha.2` release. The 95-class integration is a later local research development, not a replacement release or a new version number. Both checkpoints passed preflight on Windows. The standalone 95-class webcam test completed, and the latest desktop diagnostics verify three original-mode captures; an integrated 95-class capture remains to be verified.

## Quick start

> [!NOTE]
> The setup below is for the original 40-class release. For a clean historical source checkout, use `git switch --detach v2.0.0-alpha.2` after cloning and before running setup. For an existing dual-mode research checkout, see the separate research startup instructions below; do not change your validated Python environment or switch branches with uncommitted work merely to try the research mode.

### Requirements

- Windows x64 (developed on Windows 11), 64-bit Python 3.12, webcam and a writable local checkout.
- Internet for first-time dependency installation and optional GitHub release checks.
- An authorized copy of the frozen model checkpoint. The repository does not grant redistribution rights to dataset clips or weights.

```powershell
git clone https://github.com/shadow-leaked/indian-sign-language-recognition-bigru.git
Set-Location indian-sign-language-recognition-bigru
```

Place the trusted model at `outputs/optimized/v2/full_best.pt`.

```powershell
Get-FileHash ".\outputs\optimized\v2\full_best.pt" -Algorithm SHA256
.\Install.cmd
& ".\ISL Recognition.cmd"
```

Expected SHA-256: `20ff29de187fb67eb5c0fe46676b295f1289bcf212988ea42ebba4f3c7a93bf0`. Stop if the hash differs. Setup creates or validates `.venv_release`; this is source setup, not a standalone installer. Keep Windows protections enabled. See [Windows startup guide](WINDOWS-START.md).

For a developer with the existing compatible environment:

```powershell
& ".\.venv\Scripts\python.exe" -m app.main
```

### Recognition with speech

1. Open Recognition. Switch **Voice output** ON if you want audio.
2. Start camera and keep hands and shoulders in frame.
3. In manual mode press Capture sign and then Finish capture. Space is the keyboard equivalent while the camera is active.
4. Accepted predictions (score at least 75%, with eligible landmarks) are spoken when voice is ON.
5. Use Repeat sign aloud to replay the accepted label or Stop speech to interrupt it. Switch OFF to mute all speech without stopping recognition.

The score is an uncalibrated model output, not a guaranteed probability of correctness. Continuous mode suppresses repeated accepted labels and resets after an uncertain result. It is experimental and does not segment natural sentences.

### 95-class research startup (existing local research checkout)

The source code alone is not a model bundle. A local authorised dataset, trained checkpoints and the frozen research configuration are required. The research `.venv` is separate from `.venv_release`.

```powershell
.\.venv\Scripts\python.exe .\run_logged.py -m app.core.robust_recognition
.\.venv\Scripts\python.exe .\run_logged.py -m app.main
```

Stop the camera before selecting Robust BiGRU. Start it again, then use Capture sign for the automatic three-second clip. The confidence threshold is validation-calibrated, and rejected predictions are not spoken. Legacy feedback and candidate training are disabled in this mode. Follow the [95-class guide](docs/guides/robust-95.md) for prerequisites, verification and troubleshooting. The original release launcher is retained for its intended environment.

## Application workspace

| Page | Purpose |
|---|---|
| Recognition | Camera preview, manual capture, rolling recognition, confidence, automatic speech and review |
| Sign library | Searchable grid of 40 signs: animals (8), colours (11), pronouns (8), greetings/expressions (9), time (4) |
| History | Consented feedback records, not a complete recording of every gesture |
| Analytics | FPS, processing latency, process CPU/RAM, historical research metrics |
| Learning centre | Local PIN access, explicit consent, approval/rejection/withdrawal and isolated candidate training |
| Models | Active frozen checkpoint identity and experimental candidate manifests |
| Settings | Dark/light themes, offline voice, rate and volume |
| About | Build name, version, developer, scope and limitations |
| Updates | Installed build information, GitHub release checks, compatible digest-checked downloads and local agreement |

**Keyboard:** Space capture · Ctrl+Shift+C camera · Ctrl+R clear · Ctrl+T theme · Ctrl+Q quit.

The workspace and keyboard controls above describe the original release. The later research mode adds a model selector, automatic clip capture, calibrated confidence and timing readouts; original consent-based learning tools remain isolated from robust predictions. The original sign library should not be assumed to contain all 95 signs. See the [research integration guide](docs/guides/robust-95.md).

## Architecture

```mermaid
flowchart LR
    A[Webcam / OpenCV] --> B[32-frame clip]
    B --> C[MediaPipe Holistic]
    C --> D[141 features per frame]
    D --> E[Normalize using training statistics]
    E --> F[Optimized BiGRU]
    F --> G[Sign label + confidence]
    G --> H[Qt Quick dashboard]
    H -->|Accepted and voice ON| I[Offline Windows speech]
    H -->|Explicit consent| J[SQLite landmark feedback]
    J --> K[Administrator review]
    K -->|Approved + original replay data| L[Experimental candidate]
```

The classifier uses two bidirectional GRU layers, 96 hidden units per direction, temporal mean pooling, layer normalization and a 40-class head. Training and inference use the same feature format. The existing trusted model remains unchanged when voice is enabled.

| Technology | Role | Release environment snapshot |
|---|---|---|
| Python | Core programming language | 3.12.10 |
| MediaPipe | Landmark extraction | 0.10.21 |
| OpenCV contrib | Video capture and image processing | 4.11.0.86 |
| PyTorch | Training and CPU inference | 2.14.1+cpu |
| NumPy | Tensor preparation | 1.26.4 |
| pandas / scikit-learn | Data handling and evaluation | 2.2.3 / 1.9.1 |
| PySide6 Essentials/Addons | Qt Quick, desktop UI and speech | 6.12.1 |
| Windows SAPI | Local text-to-speech | OS component |
| SQLite | Local application database | Python standard library |
| Matplotlib / ReportLab | Research charts and PDF exports | 3.11.2 / 5.1.3 |

The complete pinned dependency snapshot is in [requirements-release.txt](requirements-release.txt). Version values describe the recorded development environment, not guarantees of package availability or security.

## Research performance

**Dataset:** selected subset of INCLUDE; 568 training + 116 validation + 116 test clips = 800. Final model: Optimized BiGRU v2. Scores are reported separately for the two evaluation partitions.

| Metric | Validation | Held-out test |
|---|---:|---:|
| Examples | 116 | 116 |
| Correct | 105 | 102 |
| Accuracy | 90.52% | 87.93% |
| Macro precision | 92.79% | — |
| Macro recall | 90.83% | — |
| Macro F1 | 90.60% | 85.51% |
| Weighted F1 | 90.27% | — |

The validation figures come from the final model evaluation record; held-out figures come from the frozen-model QA evaluation. Test metrics not present in that record are deliberately not inferred. This is a **video-level split**, not verified signer- or session-disjoint generalization.

### Historical validation figures

These figures refer to the optimized training/validation run, not the later held-out test summary.

| Confusion matrix | Row-normalized confusion matrix |
| --- | --- |
| ![Confusion matrix](docs/results/optimized/confusion_matrix.png) | ![Row-normalized confusion matrix](docs/results/optimized/confusion_matrix_normalized.png) |

| Training curves | Overall performance |
| --- | --- |
| ![Training curves](docs/results/optimized/training_curves.png) | ![Overall performance](docs/results/optimized/overall_performance.png) |

| Per-class precision | Per-class recall |
| --- | --- |
| ![Per-class precision](docs/results/optimized/precision_per_class.png) | ![Per-class recall](docs/results/optimized/recall_per_class.png) |

| Per-class F1 |
| --- |
| ![Per-class F1](docs/results/optimized/f1-score_per_class.png) |

Historical pre-speech QA: 34 automated checks passed, 0 failed, 6 blocked; coverage was measured for Python application code in an isolated sandbox. This is not complete testing or a security certification. Live accuracy, unseen signers, environment shifts and this build's audible output have not been comprehensively validated.

## Expanded 95-class research

<img src="docs/research/visuals/hero.svg" alt="Research extension: 95 isolated signs, 1,638 videos and a 13.80 percentage-point matched-protocol accuracy gain" width="100%">

**Real-Time Indian Sign Language Recognition Under Signer and Environmental Distribution Shifts** · MCA research snapshot, 26 December 2026.

The original performance figures above remain the historical 40-class record. The following sections present the expanded research as a distinct stage of the same project. No new public release is declared.

### The problem we investigate

A sign recognizer can perform well when the training and test clips include the same signers, yet perform substantially worse on unfamiliar people or degraded camera footage. This project investigates that distribution shift explicitly. It pairs a reproducible 95-class isolated-sign research framework with a local Windows desktop prototype that converts accepted predictions to text and optionally speech.

The aim is not to claim general-purpose ISL translation. It is to quantify the limits of a landmark-based classifier, improve its recognition under the tested shifts, and measure the practical cost of deployment.

![Test accuracy for the video-level baseline, signer-disjoint baseline and robust model](docs/research/visuals/research-gap.svg)

| Research milestone | Result |
| :--- | ---: |
| Selected INCLUDE videos / isolated sign classes | **1,638 / 95** |
| Manually grouped signer IDs | **10** |
| Video-level baseline, three-seed mean test accuracy | 85.32% |
| Signer-disjoint baseline, three-seed mean test accuracy | 44.37% |
| **Robust BiGRU, three-seed mean test accuracy** | **58.17%** |
| Mean test macro-F1, original → robust | 38.22% → **51.32%** |
| Feature transformation + model inference, mean | 3.46 ms |
| Physical webcam capture rate, mean (3 trials) | 27.33 FPS |

The 40.95 percentage-point baseline gap motivates signer-disjoint evaluation. The improved model recovers 13.80 points on that fixed signer-disjoint partition. The test clips differ between the two baseline protocols, so the gap is not a causal estimate of signer identity alone. The improved-model evaluation is a follow-up on the test partition previously examined during baseline development.

### Research design

![Training, validation and test partition composition](docs/research/visuals/dataset-split.svg)

| Study | Design | What it establishes |
| --- | --- | --- |
| A · Historical baseline | 40 classes, 800 clips, video-level evaluation | Original application context |
| B · Expanded baseline | 95 classes, video-level split, three training seeds | Reference performance with signer overlap |
| C · Signer-independent baseline | 95 classes, disjoint signer IDs, three seeds | More challenging generalisation protocol |
| D · Environmental stress | Five synthetic perturbations plus clean | Sensitivity to lighting, blur, resolution and noise |
| E · Feature ablation | Control, handshape, motion, robust; validation | Select a candidate without ranking on test |
| F · Frozen robust evaluation | Three seeds, clean and all five perturbations | Follow-up improvement and calibration |
| G · Deployment verification | Model benchmark, 30 replay clips, 3 webcam captures | Timing, repeatability and functionality |

All 95 classes are represented in each partition. Per-class counts are matched between B and C. Random seeds 2026–2028 change training initialisation and augmentation, not the signer partition. See [the data card](DATASET.md) and [experimental methodology](docs/research/METHODOLOGY.md).

### The recognition engine

![Robust BiGRU end-to-end architecture and feature dimensions](docs/research/visuals/architecture.svg)

The original extractor converts a video into 32 uniformly sampled frames. MediaPipe Holistic provides 126 hand coordinates, 12 upper-body coordinates and three detection indicators. The robust representation preserves body-relative coordinates, adds wrist-relative hand shape and masked temporal differences, and standardises observed features with training-only statistics. A two-layer bidirectional GRU with 96 hidden units per direction, temporal mean pooling and a compact classification head predicts 95 classes.

The final candidate contains 481,439 trainable parameters. Training uses mild spatial jitter, temporal warping and simulated hand-landmark dropout. Validation macro-F1 selects checkpoints. A temperature and rejection threshold are fitted only on validation outputs and kept frozen for test and deployment.

| Representation | Input width | Role |
| --- | ---: | --- |
| Original / control | 141 | Raw coordinates and presence flags |
| Handshape | 261 | Raw + wrist-relative hand shape |
| Motion / robust | 399 | Raw + hand shape + temporal deltas + flags |

Read the [architecture and implementation guide](docs/research/IMPLEMENTATION.md) for dimensions, training configuration, module boundaries and the annotation workflow.

### Performance under environmental shifts

![Matched seed 2026 environmental test accuracy](docs/research/visuals/environment.svg)

| Condition | Original signer-disjoint | Robust BiGRU | Change (pp) |
| --- | ---: | ---: | ---: |
| Clean | 44.37% | 59.60% | +15.23 |
| Low brightness | 39.40% | 58.28% | +18.87 |
| High brightness | 44.37% | 61.26% | +16.89 |
| Gaussian blur | 24.50% | 36.09% | +11.59 |
| Low resolution | 29.47% | 31.46% | +1.99 |
| Gaussian noise | 39.74% | 55.96% | +16.23 |

*Matched seed 2026; 302 identical test clips per condition. Changes are computed from unrounded values. Robust models were evaluated across three seeds; baseline environmental evaluation used seed 2026 only.*

Blur and low resolution remain severe weaknesses. The improved model is more accurate in every matched condition, but not necessarily less sensitive relative to its own clean accuracy. See [the full results](docs/research/RESULTS.md) for all seeds, macro-F1, tracking rates, confidence calibration and the validation ablation.

### Confidence is not certainty

![Raw and calibrated ECE, acceptance coverage and selective accuracy](docs/research/visuals/calibration.svg)

The model can reject uncertain predictions instead of always returning a sign. On the clean signer-disjoint test set, the mean accepted accuracy is 77.15% at 57.73% coverage. This is a different metric from ordinary 58.17% closed-set accuracy: rejected predictions are excluded only from the selective metric. Temperature scaling improves mean expected calibration error from 29.97% to 5.93%; calibration may deteriorate under stronger shifts.

### Violet Voice desktop application

![Illustration of the local research desktop mode, not a screenshot](docs/research/visuals/desktop.svg)

*Interface schematic; not an actual screenshot. The integrated 95-class capture flow still needs final diagnostic verification.*

| Feature | Original mode | Robust research mode |
| --- | --- | --- |
| Vocabulary | 40 signs | 95 signs |
| Capture | Manual start / finish; experimental rolling mode | Prompted three-second clip |
| Confidence | Uncalibrated 75% threshold, landmark eligibility | Validation-calibrated 49.37% threshold |
| Output | Text, optional local speech | Text, optional local speech; rejected signs not spoken |
| Feedback | Explicit consent, local review, candidate training | Disabled to isolate 40-class records |
| Environment | Original release or compatible developer environment | Validated research `.venv` with desktop dependencies |

Violet Voice retains camera controls, a sign library, local review tools, settings, reporting and update-related views. The robust mode is a local research integration, not a general-purpose translator. The existing legacy launcher and release workflow have not been replaced. See the [new research desktop guide](docs/guides/robust-95.md), [original desktop guide](docs/guides/desktop-v2.md) and [Windows startup guide](WINDOWS-START.md).

### Deployment evidence

![CPU model, replay and webcam processing measurements](docs/research/visuals/latency.svg)

| Benchmark | Measured result | Scope |
| --- | ---: | --- |
| Feature + model latency | 3.46 ms mean / 4.76 ms P95 | 200 timed windows, pre-extracted landmarks, 4 CPU threads |
| Video replay | 1.542 s mean / 1.829 s P95 | 30 unpaced test clips, 100% offline prediction agreement |
| Replay closed-set accuracy | 19/30 (63.33%) | Existing test subset; not additional independent data |
| Webcam capture FPS | 27.33 | Three unlabelled movement captures |
| Webcam post-capture processing | 1.129 s mean | Sampling, landmarks, feature transform and model |
| Webcam capture-to-prediction | 4.185 s mean | Includes the deliberate three-second recording |

The network is not the dominant compute bottleneck; landmark extraction is. Camera FPS is not recognition-update FPS. The webcam experiment verifies pipeline functionality, not the correctness of unfamiliar or unlabelled gestures. See [real-time evaluation](docs/research/REALTIME_EVALUATION.md).

### Signer Studio

<table><tr><td width="60%"><img src="docs/research/assets/studio_workspace.png" alt="Synthetic Signer Studio workspace demonstration" width="100%"></td><td><h3>Prepare the data with traceability.</h3><p>Offline video review, anonymous signer IDs, reference-assisted manual grouping, assignment confirmation, SQLite persistence and CSV exports.</p><p><strong>Privacy:</strong> demonstration imagery is synthetic. Real references and databases stay local.</p></td></tr></table>

Signer Studio V5.8 is a local annotation utility, separate from the public recognition application. Its optional reference comparison is advisory and not treated as an independently validated identity classifier. See [the annotation implementation](docs/research/IMPLEMENTATION.md#signer-studio) for workflow and limitations.

### Research scope and remaining validation

The 95-class candidate is a clip-based isolated sign recognizer, not continuous sign-language translation. The signer-disjoint experiment uses one fixed manually grouped partition, and its test partition was previously examined for the original baseline. Severe blur and low resolution remain important weaknesses. The unlabelled webcam trials establish functionality, not recognition accuracy. Integrated 95-class desktop capture, speech and comprehensive regression checks are not yet confirmed. Further model training is not required for the present research scope.

## Privacy and distribution

Camera frames are processed locally and are not saved by the app. Feedback landmarks and labels are stored only after separate consent; landmarks may still be sensitive. The local agreement receipt stays on the computer. No cloud speech service, microphone recording or cloud consent collection is present. Administrator PIN access is an application-level control, not OS-level isolation.

Optional update checks and downloads contact GitHub; source update ZIPs are checked for size, permitted host and SHA-256 digest. The app does not automatically extract, execute or install an update. Use trusted sources. The consent database, checkpoints, raw dataset, feature arrays, logs and private notes are excluded from public distribution.

The 95-class research uses the same local-first approach. Private signer grouping records, face references, original recordings, derived arrays, checkpoints, per-video predictions and execution logs remain outside public distribution. Research graphics and aggregate data are curated for publication; the synthetic Signer Studio screenshots are not participant photos. See [research evidence and publication safeguards](docs/research/EVIDENCE.md).

## Documentation

- [Dataset and attribution](DATASET.md)
- [Model card](MODEL_CARD.md)
- [Research charts and results](docs/results/README.md)
- [Desktop guide](docs/guides/desktop-v2.md)
- [Security](SECURITY.md)
- [References](REFERENCES.md)

- [Speech and voice controls](docs/guides/voice-output.md)
- [Technical overview](docs/technical-overview.md)
- [Windows source startup](WINDOWS-START.md)

### Expanded research documentation

| Document | Purpose |
| --- | --- |
| [Start here](START_HERE.md) | Reading paths for examiners, researchers and developers |
| [Research progress](docs/research/PROJECT_PROGRESS.md) | Objectives, achievements and verification status |
| [Methodology](docs/research/METHODOLOGY.md) | Signer-disjoint split, model design and experimental controls |
| [Results](docs/research/RESULTS.md) | All seeds, environmental shifts, ablation and calibration |
| [Implementation](docs/research/IMPLEMENTATION.md) | Research scripts, architecture and Signer Studio |
| [Real-time evaluation](docs/research/REALTIME_EVALUATION.md) | Replay, webcam and latency evidence |
| [95-class desktop guide](docs/guides/robust-95.md) | Local integration and test procedure |
| [Research integration notes](docs/guides/research-integration-notes.md) | Changes and release status |
| [Evidence and reproducibility](docs/research/EVIDENCE.md) | Aggregate data and publication safeguards |
| [Roadmap](docs/research/ROADMAP.md) | Remaining verification and future work |

## Credits and references

**Developer and publisher:** [Aribam Aditya Sharma](https://github.com/shadow-leaked)

- Sridhar, A., Ganesan, R. G., Kumar, P., & Khapra, M. (2020). *INCLUDE: A Large Scale Dataset for Indian Sign Language Recognition*. ACM Multimedia. [DOI 10.1145/3394171.3413528](https://doi.org/10.1145/3394171.3413528) · [Dataset project](https://github.com/AI4Bharat/INCLUDE).
- [MediaPipe Holistic](https://research.google/blog/mediapipe-holistic-simultaneous-face-hand-and-pose-prediction-on-device/) · [PyTorch](https://pytorch.org/) · [OpenCV](https://opencv.org/) · [Qt for Python](https://doc.qt.io/qtforpython-6/) · [Qt speech engines](https://doc.qt.io/qt-6/qttexttospeech-engines.html).
- [MIT license](LICENSE) applies to the original repository code. Third-party components, model weights and dataset assets have separate rights and conditions.
