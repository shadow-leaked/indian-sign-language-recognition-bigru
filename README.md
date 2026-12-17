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



</div>

## Overview

A local, CPU-based research prototype that classifies **40 isolated Indian Sign Language signs** from webcam video and converts accepted predictions to text and optional English speech. It uses a hand/upper-body landmark sequence with an optimized bidirectional GRU. Experimental rolling recognition classifies successive windows, not grammatical sentences. The application is not a general ISL translator or a replacement for an interpreter.

| 40 classes | 800 video clips | 90.52% validation accuracy | 87.93% held-out test accuracy |
| :---: | :---: | :---: | :---: |
| Five vocabulary groups | 32 frames × 141 features | Macro F1 90.60% | Macro F1 85.51% |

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

## Quick start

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

## Privacy and distribution

Camera frames are processed locally and are not saved by the app. Feedback landmarks and labels are stored only after separate consent; landmarks may still be sensitive. The local agreement receipt stays on the computer. No cloud speech service, microphone recording or cloud consent collection is present. Administrator PIN access is an application-level control, not OS-level isolation.

Optional update checks and downloads contact GitHub; source update ZIPs are checked for size, permitted host and SHA-256 digest. The app does not automatically extract, execute or install an update. Use trusted sources. The consent database, checkpoints, raw dataset, feature arrays, logs and private notes are excluded from public distribution.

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

## Credits and references

**Developer and publisher:** [Aribam Aditya Sharma](https://github.com/shadow-leaked)

- Sridhar, A., Ganesan, R. G., Kumar, P., & Khapra, M. (2020). *INCLUDE: A Large Scale Dataset for Indian Sign Language Recognition*. ACM Multimedia. [DOI 10.1145/3394171.3413528](https://doi.org/10.1145/3394171.3413528) · [Dataset project](https://github.com/AI4Bharat/INCLUDE).
- [MediaPipe Holistic](https://research.google/blog/mediapipe-holistic-simultaneous-face-hand-and-pose-prediction-on-device/) · [PyTorch](https://pytorch.org/) · [OpenCV](https://opencv.org/) · [Qt for Python](https://doc.qt.io/qtforpython-6/) · [Qt speech engines](https://doc.qt.io/qt-6/qttexttospeech-engines.html).
- [MIT license](LICENSE) applies to the original repository code. Third-party components, model weights and dataset assets have separate rights and conditions.
