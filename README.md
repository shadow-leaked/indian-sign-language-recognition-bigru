# ISL Recognition

![Version](https://img.shields.io/badge/2.0.0--alpha-Midnight_Violet-6D28D9) ![Platform](https://img.shields.io/badge/Windows-x64-2563EB) ![Classes](https://img.shields.io/badge/ISL-40_signs-087F73)

**Real-time Indian Sign Language recognition using MediaPipe and a bidirectional GRU**

[Setup](#windows-setup) · [Using the app](#using-the-app) · [Results](#research-results) · [Privacy](#privacy-and-agreements) · [Credits](#credits)

ISL Recognition classifies individual signs from a webcam on a Windows PC. Its PySide6 interface supports manual capture and experimental repeated recognition. It does not translate continuous sentences.

## 2.0.0-alpha · Midnight Violet

| Change | What you see |
|---|---|
| Added | First-run private test agreement, terms viewer and local receipt export |
| Improved | Separate cards for your installed version, release notes, downloads and update settings |
| Fixed | Long status messages and saved file paths wrap inside the Updates panel |

## Windows setup

Use the Windows source bundle with 64-bit Python 3.12, a webcam and a writable folder. Setup needs internet access for Python dependencies. The source alone cannot run recognition without the authorized model.

1. Place the trusted checkpoint at `outputs/optimized/v2/full_best.pt`.
2. Run the following commands from the project root. Wait for setup to finish successfully before launching.

```powershell
Get-FileHash .\outputs\optimized\v2\full_best.pt -Algorithm SHA256
.\Install.cmd
```

Expected SHA-256 is `20ff29de187fb67eb5c0fe46676b295f1289bcf212988ea42ebba4f3c7a93bf0`. Stop on a mismatch.

```powershell
& ".\ISL Recognition.cmd"
```

Setup uses `.venv_release`. A second PC needs its own setup and authorized model. Keep Windows protections enabled. Check local runtime logs in `logs/` for startup errors. Remove matching shortcuts with `Remove-Shortcuts.cmd`.

## Using the app

| Workspace | Task |
|---|---|
| Recognition | Start the camera, frame your shoulders and hands, then start and end a manual capture. Continuous mode repeats predictions experimentally. |
| Sign library | Browse animals (8), colours (11), pronouns (8), greetings and expressions (9), and time (4). |
| History and Analytics | Inspect feedback records, runtime statistics and prediction confidence. Confidence can be misleading on unfamiliar signs. |
| Learning centre and Models | Administrators review feedback, inspect candidates and export research summaries. Training needs approved examples and original replay data. Feedback does not replace the active model automatically. |
| Settings and About | Switch between light and dark themes and view project details. |
| Updates | Review this build, check GitHub, inspect notes, download compatible packages and export an agreement receipt. |

**Shortcuts** · Space toggles manual capture while the camera is active · Ctrl+Shift+C toggles the camera · Ctrl+R clears the result · Ctrl+T switches themes · Ctrl+Q quits.

### Update controls

Startup checks and automatic downloads are optional. The preview setting includes prerelease builds. The updater checks [GitHub Releases](https://github.com/shadow-leaked/indian-sign-language-recognition-bigru/releases) and verifies compatible ZIP downloads against the supplied SHA-256 digest. Files stay in the update cache. Installation is manual.

## Research results

```mermaid
flowchart LR
 A[Camera] --> B[MediaPipe]
 B --> C[32 frames × 141 features]
 C --> D[BiGRU]
 D --> E[Sign and confidence]
 E -->|Separate consent| F[Local feedback]
 F --> G[Admin review]
```

**INCLUDE subset** · 800 videos · 40 classes · 568 training · 116 validation · 116 test

| Validation metric | Control | Optimized v2 | Change |
|---|---:|---:|---:|
| Accuracy | 87.07% | **90.52%** | +3.45 points |
| Macro F1 | 87.57% | **90.60%** | +3.03 points |

The earlier retrained baseline scored 85.34% accuracy and 84.42% macro F1 on 116 held-out test clips. Those figures describe a different model and split from the validation table. The split is video-level. Performance on unseen signers and live webcams remains unverified.

| Validation confusion matrix | Training curves |
|---|---|
| ![Confusion matrix](docs/results/optimized/confusion_matrix.png) | ![Training history](docs/results/optimized/training_curves.png) |

## Privacy and agreements

The first-run agreement records a random ID, time, app version and terms revision and hash under `%LOCALAPPDATA%\ISL Recognition\agreements`. Declining exits. Deleting the receipt or changing the terms triggers another prompt. Export creates a local copy. The app does not transmit receipts.

Camera processing is local. Feedback saves normalized landmarks and prediction or correction details with separate consent. Raw video is excluded. GitHub receives ordinary network requests during update checks and downloads.

## Credits

**Developer and publisher** · [Aribam Aditya Sharma](https://github.com/shadow-leaked)

- [INCLUDE](https://github.com/AI4Bharat/INCLUDE) by Advaith Sridhar, Rohith Gandhi Ganesan, Pratyush Kumar and Mitesh M. Khapra, ACM Multimedia 2020. [Dataset mirror](https://huggingface.co/datasets/manojkumarcs/INCLUDE_Dataset).
- [MediaPipe](https://github.com/google-ai-edge/mediapipe) · [PyTorch](https://pytorch.org/) · [OpenCV](https://opencv.org/) · [Qt for Python](https://doc.qt.io/qtforpython-6/)
- [MIT licence](LICENSE) for original source. Dataset, checkpoint and third-party rights are separate.
