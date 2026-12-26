# Real-Time Indian Sign Language Recognition Under Signer and Environmental Distribution Shifts

**MCA research project · Progress report · 26 December 2026**

[![Research status](https://img.shields.io/badge/research-validation%20complete-16867c)](#current-status) [![Vocabulary](https://img.shields.io/badge/vocabulary-95%20signs-386aa5)](#dataset-and-annotation) [![Evaluation](https://img.shields.io/badge/evaluation-signer%20disjoint-7955a5)](#what-we-have-learned)

> **Start here.** This report explains the problem, the software built, the data, the experiments, the results and what remains to be done. It is a dated research snapshot, not a claim that the dissertation or the final deployment is complete.

| 1,638 | 95 | 10 | 6 |
|:---:|:---:|:---:|:---:|
| Annotated videos | Isolated signs | Anonymous signer IDs | Environmental conditions (including clean) |

## Contents

| Document | Purpose |
|---|---|
| [Project progress](PROJECT_PROGRESS.md) | Overview for readers, supervisor and reviewers |
| [Research methodology](METHODOLOGY.md) | Dataset, architecture, split, experimental controls and feature engineering |
| [Experimental results](RESULTS.md) | Measured results, charts, interpretation and limitations |
| [Software and reproduction guide](IMPLEMENTATION.md) | Signer Studio, Python modules, output structure and reproducible commands |
| [Roadmap and remaining work](ROADMAP.md) | Milestone status, final candidate, outstanding evaluation and deployment |

## 1. Why this project exists

A sign recognition model may perform well on recordings of people represented in its training set, yet struggle when a new person signs the same word, or when the camera image becomes darker, blurred or less detailed. A random split of videos can hide this weakness when the same signers appear in both training and testing.

The project investigates both **signer distribution shift** (changes in who signs) and **environmental distribution shift** (changes in the recording input). It uses a MediaPipe landmark pipeline and a bidirectional gated recurrent unit (BiGRU) classifier. The goal is to understand reliability and improve it, not merely report the highest possible accuracy.

This is **isolated, closed-vocabulary ISL word recognition**, not continuous sign-language translation. The original Violet Voice prototype provides the starting point for a webcam-based system; the improved 95-class model has not yet been deployed or benchmarked in real time.

## 2. Research objectives and evidence

| Synopsis objective | What has been achieved | Status |
|---|---|---|
| Video-based ISL recognition with MediaPipe and GRU | Original 40-class system; expanded 95-class BiGRU baselines | Complete for offline recognition |
| Evaluate signers excluded from training | Manual signer metadata; fixed signer-disjoint train/validation/test split | Complete for one grouping |
| Investigate changes in recording conditions | Clean control plus five synthetic perturbations, applied before extraction | Baseline experiment complete |
| Measure accuracy, macro-F1 and inference latency | Accuracy, F1, precision, recall, learning curves and error analysis | Latency outstanding |
| Real-time label display and optional speech | Existing Violet Voice prototype, originally 40 classes | Improved-model integration and validation outstanding |

## 3. What we built

```mermaid
flowchart TD
    A[INCLUDE Selected video dataset] --> B[Signer Studio manual annotation]
    B --> C[Signer IDs and audit-ready CSV]
    C --> D[Signer-disjoint and video-level partitions]
    A --> E[MediaPipe landmarks]
    E --> F[32 x 141 feature arrays]
    D --> G[BiGRU baseline training]
    F --> G
    G --> H[Clean and environmental evaluation]
    H --> I[Error analysis and reproducibility]
    F --> J[Hand-shape and motion features]
    J --> K[Robustness-aware BiGRU validation]
    K -. planned .-> L[Final test and environmental evaluation]
    L -. planned .-> M[Violet Voice real-time integration]
```

**Three deliverables:** (1) Signer Studio, an offline manual annotation tool; (2) the controlled research pipeline and frozen experimental baselines; (3) an improved recognition candidate designed to tolerate variation and missing landmarks. The existing Violet Voice prototype is separate from these new research runs.

## 4. Dataset and annotation

![Dataset composition by category](assets/dataset_categories.png)

The existing 40-class, 800-video dataset was expanded to the full local inventory of 1,638 videos across 95 signs and eight categories. All 1,638 records have assigned anonymous signer IDs. Signer identity consistency is based on manual grouping, not independently verified biometric ground truth. The SHA-256 content audit reported zero exact duplicate groups. It cannot exclude near-duplicates.

![Signer Studio actual synthetic-demo screenshot](assets/studio_workspace.png)

*Signer Studio V5.7 running with synthetic demo material. The subsequent V5.8 keyboard fix is not shown in this screenshot. No real dataset participant images are used in this documentation.*

![Signer distribution and split](assets/signer_split.png)

| Partition | Videos | Signer IDs | Classes |
|---|---:|---|---:|
| Training | 1,043 | S001, S003, S007, S009, S010 | 95 |
| Validation | 293 | S004, S006 | 95 |
| Test | 302 | S005, S008, S011 | 95 |

The video-level baseline uses exactly the same per-class partition counts but allows signer overlap. This makes the two protocols more comparable without implying they evaluate identical clips.

## 5. What we have learned

![Baseline accuracy over three seeds](assets/baseline_seeds.png)

Across three training seeds, the expanded baseline achieved **85.32 ± 2.02%** video-level test accuracy and **44.37 ± 6.62%** signer-independent test accuracy (sample SD). The observed average gap is 40.95 percentage points. This shows a persistent generalisation problem on this particular signer grouping. The protocols have different test sets, so the gap is not a pure causal estimate of signer identity.

![Environmental accuracy comparison](assets/environment_accuracy.png)

Blur and low resolution caused the largest measured degradation among the chosen perturbations. For seed 2026, video-level accuracy fell from 85.76% to 35.10% under blur, while signer-independent accuracy fell from 44.37% to 24.50%. This provides evidence of both signer and environmental vulnerability in the baseline pipeline.

![Improved model seed comparison](assets/robust_seeds.png)

The latest validation-only experiments select **`robust` as the leading candidate**: mean validation macro-F1 64.13 ± 2.55% versus 62.64 ± 2.79% for `motion`, using three seeds each. The difference is 1.49 percentage points. These are validation results, not an improved test accuracy claim. Neither candidate has yet been evaluated on the held-out test set in the supplied results.

## 6. Current status

| Stage | Status | Evidence |
|---|---|---|
| Annotation and dataset audit | Complete | All 1,638 assigned; 95 classes; 10 IDs |
| Landmark extraction | Complete | 1,638 valid float32 arrays, fresh extraction |
| Baseline training and test | Complete | Two protocols, three seeds each |
| Environmental baseline | Complete | 12 model-condition combinations for seed 2026 |
| Error analysis | Complete for initial baseline | Class, signer, hand-detection analysis |
| Feature ablation | Complete for seed 2026 | Four variants |
| Improved variant reproducibility | Complete for motion and robust | Three validation seeds each |
| Candidate freeze and calibration | Next | Robust nominated; deployment policy not fixed |
| Improved held-out test and environment | Pending | No supplied results |
| Additional signer partitions | Pending | Sensitivity beyond one split not established |
| Real-time latency and webcam study | Pending for improved model | No measured latency in supplied results |
| Final integration and dissertation | Pending | See [roadmap](ROADMAP.md) |

## 7. Reading the numbers correctly

- Accuracy is the proportion of correct predictions. Macro-F1 averages the class-level F1 scores equally across the vocabulary; it exposes weak class coverage that accuracy can conceal.
- Validation is for choosing models and settings. Test is for assessing a frozen model. Do not compare a validation score directly with a test score.
- A percentage point (pp) is an absolute difference between percentages. Standard deviation describes variation across training seeds on the same split; it does not quantify uncertainty across all possible signers.
- The environmental conditions are synthetic stress tests at one severity each. Real-world camera placement, lighting, backgrounds and motion blur may behave differently.

## 8. Project location

Original recognition project: [indian-sign-language-recognition-bigru](https://github.com/shadow-leaked/indian-sign-language-recognition-bigru) (repository URL provided during development; its live contents were not rechecked for this report). Signer Studio is intended to be independently publishable; a separate repository was proposed, but publication is not verified here.

Continue with the [methodology](METHODOLOGY.md), [full experimental results](RESULTS.md), [reproduction guide](IMPLEMENTATION.md) or [remaining roadmap](ROADMAP.md).
