<div align="center">

<img src="docs/assets/banner.svg" width="100%" alt="Real-Time Indian Sign Language Recognition using MediaPipe and Optimized BiGRU by Aribam Aditya Sharma">

# Real-Time Indian Sign Language Recognition

### MediaPipe Holistic · Bidirectional GRU · PyTorch · OpenCV

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-CPU-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-Holistic-009688?style=for-the-badge&logo=google&logoColor=white)](https://github.com/google-ai-edge/mediapipe)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer_Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)

![Architecture](https://img.shields.io/badge/Architecture-BiGRU-8B5CF6?style=flat-square)
![Dataset](https://img.shields.io/badge/Dataset-INCLUDE-0891B2?style=flat-square)
![Classes](https://img.shields.io/badge/Classes-40-10B981?style=flat-square)
![Accuracy](https://img.shields.io/badge/Baseline_Accuracy-85.34%25-22C55E?style=flat-square)
![Status](https://img.shields.io/badge/Status-Experimental-F59E0B?style=flat-square)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](LICENSE)

**A landmark-based deep learning research project for isolated Indian Sign Language recognition and webcam-based gesture classification.**

Developed by **Aribam Aditya Sharma**

[Overview](#overview) ·
[Results](#performance) ·
[Architecture](#architecture) ·
[Dataset](#dataset) ·
[Installation](#installation) ·
[Training](#training) ·
[References](#references) ·
[Developer](#developer)

</div>

---

## Overview

Indian Sign Language (ISL) is an important medium of communication
within India's Deaf and hard-of-hearing communities.

This project investigates a computationally efficient approach to
isolated Indian Sign Language recognition using MediaPipe landmarks
and Bidirectional Gated Recurrent Units (BiGRU).

Rather than processing entire high-resolution video frames through
a computationally expensive visual backbone, the system extracts
structured hand and upper-body landmarks and learns their temporal
relationships.

The project is designed around CPU-compatible experimentation,
reproducible evaluation and future investigation of generalization
under signer and environmental distribution shifts.

### Research objectives

- Recognize isolated Indian Sign Language gestures.
- Investigate temporal landmark-based deep learning.
- Improve classification accuracy, precision, recall and F1 score.
- Explore computationally efficient webcam inference.
- Investigate robustness to signer and environmental variation.
- Document model limitations and experimental results transparently.

> This is a research prototype, not a complete sign-language
> translation system or a replacement for qualified interpreters.

---

## Performance

<div align="center">

<img src="docs/assets/baseline.svg" width="100%" alt="Indian Sign Language recognition baseline accuracy precision recall and F1 score">

</div>

### Verified baseline results

| Evaluation metric | Result |
|---|---:|
| Test accuracy | **85.34%** |
| Macro precision | **86.90%** |
| Macro recall | **85.42%** |
| Macro F1 score | **84.42%** |
| Best validation accuracy | 87.07% |
| Correct test predictions | 99 |
| Incorrect test predictions | 17 |
| Test samples | 116 |
| Sign classes | 40 |
| Best checkpoint epoch | 61 |

### Model development comparison

See the verified experimental results section below.

The baseline evaluation uses a local video-level held-out split.
Signer-independent performance has not been established.

Optimized results will be reported only after the relevant
experiments have been evaluated.

<details>
<summary><b>Understanding the evaluation metrics</b></summary>

### Accuracy

The proportion of all test samples classified correctly.

$$Accuracy = \frac{Correct\ Predictions}{Total\ Predictions}$$

### Precision

The proportion of predicted instances of a class that are correct.

$$Precision = \frac{TP}{TP+FP}$$

### Recall

The proportion of actual instances of a class recognized correctly.

$$Recall = \frac{TP}{TP+FN}$$

### F1 score

The harmonic mean of precision and recall.

$$F_1 = \frac{2 \times Precision \times Recall}{Precision+Recall}$$

Macro averaging assigns equal importance to each sign class.

</details>

---

## Architecture

<img src="docs/assets/architecture.svg" width="100%" alt="MediaPipe and Bidirectional GRU sign language recognition architecture">

### End-to-end processing pipeline

```mermaid
flowchart TD
    A["INCLUDE Video / Webcam"] --> B["MediaPipe Holistic"]
    B --> C["Hand and Upper-Body Landmarks"]
    C --> D["Fixed 32-Frame Sequence"]
    D --> E["141 Features per Frame"]
    E --> F{"Training?"}
    F -->|Yes| G["Training-Only Augmentation"]
    F -->|No| H["Normalization"]
    G --> H
    H --> I["Bidirectional GRU Layer 1"]
    I --> J["Bidirectional GRU Layer 2"]
    J --> K["Temporal Mean Pooling"]
    K --> L["Layer Normalization"]
    L --> M["Fully Connected Layer"]
    M --> N["ReLU and Dropout"]
    N --> O["40-Class Output"]
    O --> P["Softmax Confidence"]
    P --> Q["Predicted ISL Sign"]

    classDef input fill:#123047,stroke:#22d3ee,color:#ffffff
    classDef neural fill:#302452,stroke:#a78bfa,color:#ffffff
    classDef output fill:#123d36,stroke:#34d399,color:#ffffff

    class A,B,C,D,E input
    class I,J,K,L,M,N neural
    class O,P,Q output
```

### Feature representation

<img src="docs/assets/feature_representation.svg" width="100%" alt="141 dimensional hand and upper body landmark representation">

| Feature group | Calculation | Dimensions |
|---|---|---:|
| Left hand landmarks | 21 x 3 | 63 |
| Right hand landmarks | 21 x 3 | 63 |
| Upper-body landmarks | 6 x 2 | 12 |
| Detection indicators | 3 | 3 |
| **Total** | | **141** |

Each input sequence contains 32 frames.

```text
Input tensor
    |
    +-- Batch dimension
    +-- Temporal dimension: 32
    +-- Feature dimension: 141
```

### Bidirectional GRU

```mermaid
flowchart LR
    X1["Frame 1"] --> F1["Forward GRU"]
    X2["Frame 2"] --> F2["Forward GRU"]
    X3["Frame 3"] --> F3["Forward GRU"]

    F1 --> F2 --> F3

    X1 --> B1["Backward GRU"]
    X2 --> B2["Backward GRU"]
    X3 --> B3["Backward GRU"]

    B3 --> B2 --> B1

    F1 --> C["Combined representation"]
    F2 --> C
    F3 --> C
    B1 --> C
    B2 --> C
    B3 --> C

    C --> P["Temporal pooling"]
    P --> Y["Sign classification"]
```

<details>
<summary><b>Detailed model configuration</b></summary>

| Hyperparameter | Baseline configuration |
|---|---|
| Input size | 141 |
| Sequence length | 32 |
| GRU hidden size | 96 per direction |
| GRU layers | 2 |
| Bidirectional | True |
| Combined hidden representation | 192 |
| Dense hidden size | 96 |
| Dropout | 0.15 |
| Output classes | 40 |
| Optimizer | AdamW |
| Learning rate | 0.001 default |
| Weight decay | 0.0001 |
| Batch size | 8 default |
| Loss function | Cross-entropy |
| Gradient clipping | 1.0 |
| Device | CPU |

The baseline architecture processes a fixed sequence using
forward and backward recurrent representations. Therefore,
it requires a video clip or temporal window and is not
strictly causal streaming.

</details>

---

## Dataset

<img src="docs/assets/dataset_distribution.svg" width="100%" alt="INCLUDE dataset training validation and testing distribution">

The project uses a selected subset of the INCLUDE dataset.

| Dataset property | Value |
|---|---:|
| Selected videos | 800 |
| Sign classes | 40 |
| Training samples | 568 |
| Validation samples | 116 |
| Testing samples | 116 |

### Dataset categories

- Animals
- Colours
- Greetings
- Pronouns
- Selected time-related signs

The 40 classes are a selected vocabulary rather than the
complete INCLUDE dataset.

<details>
<summary><b>Dataset acquisition and attribution</b></summary>

Obtain the dataset from its official distribution.

- [AI4Bharat INCLUDE](https://github.com/AI4Bharat/INCLUDE)
- [Hugging Face Dataset](https://huggingface.co/datasets/ai4bharat/INCLUDE)
- [Original Research Publication](https://doi.org/10.1145/3394171.3413528)

The dataset was introduced by Advaith Sridhar, Rohith Gandhi
Ganesan, Pratyush Kumar and Mitesh Khapra at ACM Multimedia 2020.

Raw videos, derived landmarks and model checkpoints are not
included in this repository.

See [DATASET.md](DATASET.md) for attribution and usage details.

</details>

---

## Technology Stack

<div align="center">

| Technology | Purpose |
|---|---|
| Python | Core application development |
| PyTorch | Deep learning and model inference |
| MediaPipe | Hand and pose landmark extraction |
| OpenCV | Video processing and webcam interface |
| NumPy | Numerical feature processing |
| Pandas | Dataset and experiment management |
| Scikit-learn | Classification evaluation |
| Matplotlib | Performance visualization |
| Mermaid | Architecture documentation |
| Git | Version control |

</div>

---

## Repository Structure

```text
indian-sign-language-recognition-bigru/
|
|-- src/
|   |-- config.py
|   |-- prepare_dataset.py
|   |-- extract_landmarks.py
|   |-- model.py
|   |-- train.py
|   |-- train_fresh.py
|   |-- train_optimized.py
|   |-- evaluate.py
|   |-- evaluate_fresh.py
|   |-- webcam.py
|   |-- webcam_fresh.py
|   |-- analyze_performance.py
|   |-- plot_training.py
|   +-- generate_repository_graphics.py
|
|-- docs/
|   |-- assets/
|   |-- architecture/
|   +-- results/
|
|-- .gitignore
|-- requirements.txt
|-- DATASET.md
|-- MODEL_CARD.md
|-- REFERENCES.md
|-- CITATION.cff
+-- README.md
```

Local directories such as datasets, processed features, model
outputs, backups and virtual environments are excluded from Git.

---

## Installation

### 1. Clone the repository

```powershell
git clone https://github.com/shadow-leaked/indian-sign-language-recognition-bigru.git
cd indian-sign-language-recognition-bigru
```

### 2. Create a Python environment

```powershell
python -m venv .venv
```

### 3. Install CPU-compatible PyTorch

```powershell
& ".\.venv\Scripts\python.exe" -m pip install torch --index-url https://download.pytorch.org/whl/cpu
```

### 4. Install project dependencies

```powershell
& ".\.venv\Scripts\python.exe" -m pip install numpy==1.26.4 pandas==2.2.3 mediapipe==0.10.21 opencv-contrib-python==4.11.0.86 scikit-learn matplotlib
```

### 5. Prepare local data

Download INCLUDE through its official distribution.

The current training workflow requires the locally selected
dataset, extracted landmark report, feature arrays and saved
split assignments.

Some legacy scripts may require local path adjustments.

A clean-clone end-to-end reproduction test remains pending.

---

## Training

### Baseline training

```powershell
& ".\.venv\Scripts\python.exe" ".\src\train_fresh.py" --mode full
```

### Controlled optimization experiment

```powershell
& ".\.venv\Scripts\python.exe" ".\src\train_optimized.py" --run control --epochs 100 --no-augmentation
```

### Augmented training experiment

```powershell
& ".\.venv\Scripts\python.exe" ".\src\train_optimized.py" --run v2 --epochs 100
```

Use unique run names for new experiments.

### Training visualization

```powershell
& ".\.venv\Scripts\python.exe" ".\src\plot_training.py" --run v2
```

### Experimental optimization strategy

```mermaid
flowchart TD
    A["Existing BiGRU Baseline"] --> B["Matched Training Control"]
    B --> C["Training-Only Augmentation"]
    C --> D["Adaptive Learning Rate"]
    D --> E["Validation Macro F1 Selection"]
    E --> F["Early Stopping"]
    F --> G["Independent Evaluation"]
    G --> H{"Measured improvement?"}
    H -->|Yes| I["Candidate Model"]
    H -->|No| J["Investigate Errors"]
    J --> B
```

The experimental pipeline investigates conservative landmark
augmentation, learning-rate scheduling, early stopping and
validation macro F1-based checkpoint selection.

These modifications are research hypotheses rather than
guaranteed performance improvements.

---

## Evaluation

Evaluate the existing baseline checkpoint:

```powershell
& ".\.venv\Scripts\python.exe" ".\src\evaluate_fresh.py"
```

Generate the detailed performance analysis:

```powershell
& ".\.venv\Scripts\python.exe" ".\src\analyze_performance.py"
```

The analysis includes:

- Confusion matrix.
- Normalized confusion matrix.
- Per-class precision, recall and F1.
- Misclassified predictions.
- Confidence distribution.
- Confidence threshold and coverage analysis.
- Model comparison.
- Improvement recommendations.

Test-set results must not be used repeatedly for hyperparameter
selection.

---

## Webcam Recognition

Launch the existing baseline webcam demonstration:

```powershell
& ".\.venv\Scripts\python.exe" ".\src\webcam_fresh.py"
```

The webcam pipeline requires a compatible local trained checkpoint.

The demonstration classifies isolated signs from a captured
sequence or temporal window.

Live inference latency, FPS, rejection coverage and unseen-signer
performance have not yet been independently benchmarked.

---

## Research Methodology

<details>
<summary><b>Data integrity and reproducibility</b></summary>

- Preserve sample identities and split assignments.
- Calculate normalization statistics from training data only.
- Apply augmentation exclusively to training samples.
- Preserve detection flags and missing-landmark conventions.
- Record experimental configurations and epoch-level metrics.
- Compare controlled training variants.
- Select candidate models using validation results.
- Reserve independent data for final generalization claims.

</details>

<details>
<summary><b>Planned feature engineering experiments</b></summary>

Potential future improvements include:

- Explicit landmark velocity features.
- Temporal attention pooling.
- Improved missing-landmark handling.
- Additional signer diversity.
- Signer-disjoint evaluation.
- Confidence calibration and rejection.
- Webcam latency measurement.

These are planned investigations, not completed features.

</details>

---

## Limitations

| Limitation | Research implication |
|---|---|
| Restricted vocabulary | Only 40 selected sign classes |
| Small training subset | Limited signer and gesture diversity |
| Video-level split | Signer independence not established |
| Fixed-length input | Temporal sampling may discard information |
| Landmark dependence | Occlusion and tracking errors affect predictions |
| No facial landmark features | Non-manual linguistic information is limited |
| Softmax confidence | Not necessarily calibrated |
| Webcam benchmarking | Real-world performance remains unverified |
| Isolated sign classification | Not continuous sentence translation |

The system is an experimental research prototype and should
not be used as the sole means of communication in critical settings.

---

## Development Roadmap

- [x] Dataset selection
- [x] MediaPipe landmark extraction
- [x] Baseline BiGRU implementation
- [x] Held-out video evaluation
- [x] Baseline webcam pipeline
- [x] Experimental training optimization code
- [ ] Complete controlled optimization comparison
- [ ] Evaluate explicit motion features
- [ ] Investigate temporal attention
- [ ] Conduct signer-disjoint evaluation
- [ ] Benchmark webcam latency and throughput
- [ ] Verify clean-clone reproducibility
- [ ] Evaluate continuous recognition extensions

---

## References

This project acknowledges the original INCLUDE dataset authors,
the MediaPipe research team, foundational recurrent neural
network research and the open-source scientific computing community.

1. [INCLUDE Dataset - Sridhar et al., 2020](https://doi.org/10.1145/3394171.3413528)
2. [GRU - Cho et al., 2014](https://arxiv.org/abs/1406.1078)
3. [Bidirectional RNN - Schuster and Paliwal, 1997](https://doi.org/10.1109/78.650093)
4. [MediaPipe - Lugaresi et al., 2019](https://arxiv.org/abs/1906.08172)
5. [MediaPipe Hands - Zhang et al., 2020](https://arxiv.org/abs/2006.10214)
6. [AdamW - Loshchilov and Hutter, 2019](https://arxiv.org/abs/1711.05101)
7. [PyTorch - Paszke et al., 2019](https://arxiv.org/abs/1912.01703)

For the complete reference list, see [REFERENCES.md](REFERENCES.md).

### Cite this project

If this repository contributes to your research, please cite
the project and the original INCLUDE dataset.

```bibtex
@software{sharma2026isl,
  author = {Aribam Aditya Sharma},
  title = {Real-Time Indian Sign Language Recognition Using MediaPipe and Optimized BiGRU},
  year = {2026},
  url = {https://github.com/shadow-leaked/indian-sign-language-recognition-bigru}
}
```

See [CITATION.cff](CITATION.cff) for machine-readable citation data.

---

## Developer

<div align="center">

<img src="docs/assets/developer.svg" width="100%" alt="Project developer Aribam Aditya Sharma">

[![GitHub](https://img.shields.io/badge/GitHub-shadow--leaked-181717?style=for-the-badge&logo=github)](https://github.com/shadow-leaked)
[![Portfolio](https://img.shields.io/badge/Portfolio-Website-0891B2?style=for-the-badge)](https://noirxgaruda.rjsblog.in/)

**Aribam Aditya Sharma**

Computer Vision · Machine Learning · Artificial Intelligence

</div>

---

## License and Third-Party Rights

## License

Copyright (c) 2026 Aribam Aditya Sharma.

The original source code of this project is licensed
under the MIT License. See [LICENSE](LICENSE) for details.

The INCLUDE dataset, third-party libraries, pretrained
models and other externally sourced materials remain
subject to their respective licences and usage terms.

This licence does not grant additional rights over
third-party datasets or materials.

---

<div align="center">

**Indian Sign Language Recognition**

Research · Accessibility · Computer Vision

Developed by Aribam Aditya Sharma

[Back to top](#real-time-indian-sign-language-recognition)

</div>


---

## Performance Analytics Dashboard

Explore the complete experimental results, confusion matrices,
class-level performance, confidence analysis and training curves.

[Open the complete performance evaluation gallery](docs/results/README.md)



<!-- VERIFIED_RESULTS_START -->
## Verified experimental results

| Metric | Baseline (test) | Control (validation) | Optimized (validation) |
|---|---:|---:|---:|
| Accuracy | 85.34% | 87.07% | **90.52%** |
| Macro precision | 86.90% | 89.21% | **92.79%** |
| Macro recall | 85.42% | 87.50% | **90.83%** |
| Macro F1-score | 84.42% | 87.57% | **90.60%** |
| Weighted F1-score | 84.17% | 87.14% | **90.27%** |
| Balanced accuracy | 85.42% | 87.50% | **90.83%** |

Optimized validation accuracy improved by **3.45 percentage points** over the control.

> Baseline results use the test split. Control and optimized results use the validation split. These are not directly comparable across splits. Signer-independent evaluation has not been established.

![Optimized performance](docs/results/optimized/overall_performance.svg)

![Optimized training curves](docs/results/optimized/training_curves.svg)

[View complete performance dashboard](docs/results/README.md)

<!-- VERIFIED_RESULTS_END -->
