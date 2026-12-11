<p align="center">

![Repository visits](https://laobi.icu/badge?page_id=shadow-leaked.indian-sign-language-recognition-bigru&left_text=Repository%20Visits&left_color=%2330254A&right_color=%237C3AED&logo=github)

</p>

<div align="center">

<img src="docs/assets/desktop-v2-banner.svg" alt="ISL Recognition — desktop research application" width="100%" />

[![Release](https://img.shields.io/badge/version-2.0.0--alpha-8B5CF6)](docs/guides/desktop-v2-changelog.md) [![Python](https://img.shields.io/badge/Python-3.12-3776AB)](https://www.python.org/) [![Qt](https://img.shields.io/badge/UI-Qt%20Quick-41CD52)](https://www.qt.io/) [![License](https://img.shields.io/badge/license-MIT-64748B)](LICENSE)

**CPU-first Indian Sign Language recognition · Research prototype**

[Overview](#overview) · [Results](#research-results) · [Run locally](#run-locally) · [Limitations](#limitations) · [Developer](#developer)

</div>

## Overview

ISL Recognition combines MediaPipe landmark extraction, a bidirectional GRU classifier and a PySide6 / Qt Quick desktop interface for recognizing 40 isolated Indian Sign Language classes. It supports manual capture, experimental rolling-window recognition, consent-based feedback, administrator review and experimental fine-tuning. Candidate models are not automatically deployed.

<img src="docs/assets/desktop-v2-pipeline.svg" alt="Camera to landmarks to BiGRU to recognition and reviewed feedback" width="100%" />

## Research results

<img src="docs/assets/desktop-v2-results.svg" alt="Control and optimized validation accuracy and macro F1" width="100%" />

| Metric | Control validation | Optimized validation |
|---|---:|---:|
| Accuracy | 87.07% | 90.52% |
| Macro F1 | 87.57% | 90.60% |
| Correct predictions | 101/116 | 105/116 |

800 clips, 40 classes; train/validation/test: 568/116/116. The optimized checkpoint was selected on historical validation data. The earlier baseline test accuracy was 85.34% (99/116); this is not a like-for-like comparison with validation accuracy. CPU synthetic-input inference: median 2.77 ms, P95 3.55 ms, excluding capture and landmark extraction.

[Full research results](docs/results/README.md) · [Dataset](DATASET.md) · [Model card](MODEL_CARD.md) · [References](REFERENCES.md)

## Desktop application

| Workspace | Function |
|---|---|
| Recognition | Webcam capture, predictions and confidence |
| Active learning | Consented landmark feedback and administrator review |
| Analytics | Historical results, process telemetry and aggregate exports |
| Models | Experimental fine-tuning and candidate inspection |
| Sign library | Searchable, categorized vocabulary |
| History / Settings | Local records and appearance controls |

## Run locally

Windows PowerShell, Python 3.12, CPU PyTorch and a webcam. The original ML environment and desktop dependencies must be available. See [desktop setup](docs/guides/desktop-v2.md) for setup and artifact prerequisites.

```powershell
& ".\.venv_app\Scripts\python.exe" -m app.main
# Or use the logged launcher:
.\launch_app.ps1
```

## Privacy and security

Feedback landmarks are saved locally only after consent. Raw video is not persisted by the feedback workflow. The local administrator PIN is not an operating-system security boundary. Keep app data, logs, datasets and checkpoints outside Git. See [security policy](SECURITY.md) and [desktop security notes](docs/guides/desktop-v2.md#security).

## Limitations

- Isolated sign classification, not continuous sentence translation.
- Signer-disjoint generalization and webcam preprocessing parity are not established.
- Confidence scores are uncalibrated; historical validation is not independent deployment evidence.
- Fine-tuning and candidate deployment require further validation; automatic deployment is disabled.
- Alpha software; not a production accessibility or safety-critical system.

## Developer

**Aribam Aditya Sharma** · [GitHub](https://github.com/shadow-leaked) · [Portfolio](https://noirxgaruda.rjsblog.in/)

Original source code is MIT licensed. Third-party datasets, models and libraries retain their respective terms. See [citation metadata](CITATION.cff).
