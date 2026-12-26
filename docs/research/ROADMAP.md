# Research progress roadmap and next experiments

[← Project overview](PROJECT_PROGRESS.md) · [Results](RESULTS.md) · [Reproduction guide](IMPLEMENTATION.md)

**Status date: 26 December 2026.** This is a progress snapshot rather than a percentage-of-work estimate. Checkboxes reflect completed deliverables, not effort or time remaining.

## 1. Milestone checklist

- [x] Original 40-class BiGRU and Violet Voice prototype
- [x] Signer Studio annotation interface and keyboard workflow
- [x] Manual annotation of 1,638 clips and CSV export
- [x] Dataset audit and exact-duplicate content check
- [x] Signer-independent and matched video-level partitions
- [x] Fresh landmark extraction for all 95 classes
- [x] Expanded video-level and signer-independent baseline training
- [x] Baseline held-out evaluation and initial error analysis
- [x] Baseline environmental and combined distribution-shift experiments
- [x] Baseline training reproducibility: three seeds per protocol
- [x] Improved feature engineering and seed-2026 ablation
- [x] Motion and robust validation: three seeds each
- [ ] Freeze candidate and confidence calibration protocol
- [ ] Improved held-out test and environmental evaluation
- [ ] Additional signer-disjoint partition study
- [ ] Real-time latency and throughput benchmarking
- [ ] Personal webcam case study and updated Violet Voice integration
- [ ] Final dissertation, model card, release review and presentation

```mermaid
flowchart TD
    A[Annotation and data audit: done] --> B[Baseline research: done]
    B --> C[Environmental experiments: done]
    C --> D[Feature ablation and seed validation: done]
    D --> E[Freeze robust candidate: next]
    E --> F[Follow-up test and environmental evaluation]
    F --> G[Additional signer partition study]
    E --> H[Validation-only confidence calibration]
    H --> I[Real-time benchmark and webcam case study]
    G --> J[Dissertation and reproducibility release]
    I --> J
    classDef done fill:#dcefe8,stroke:#16867c,color:#173d37
    classDef next fill:#fff0dc,stroke:#bc7737,color:#533619
    class A,B,C,D done
    class E next
```

## 2. Current decision: nominate the robust variant

| Candidate | Validation accuracy, mean ± SD | Validation macro-F1, mean ± SD | Parameters |
|---|---:|---:|---:|
| Motion | 67.35 ± 2.76% | 62.64 ± 2.79% | 481,439 |
| Robust | 68.26 ± 2.71% | 64.13 ± 2.55% | 481,439 |

![Latest validation comparison](assets/robust_seeds.png)

Nominate `robust` because its mean validation macro-F1 is highest across the three matched seeds. This is a model-family selection, not proof that the model is superior on the test set. Retain the original, control, handshape and motion checkpoints for comparisons.

**Recommended next decision:** freeze the robust configuration and all three checkpoints before any further test evaluation. Use mean ± sample SD over all three seeds for the primary clean test result. If a single deployment checkpoint is needed, define the choice from validation only (e.g. highest validation macro-F1, seed 2026 in the supplied CSV). Do not choose whichever checkpoint performs best on the test set.

## 3. Follow-up evaluation plan (not executed)

1. Implement a separate evaluator for the 399-dimensional improved checkpoint, loading the exact training feature transform, ordered labels, stored normalization statistics and model configuration. Check hashes and manifest consistency, and reproduce its validation metrics before test inference.
2. Freeze confidence calibration and rejection rules on validation only. If using temperature scaling, fit temperature to validation logits; select any rejection threshold using a declared coverage/accuracy trade-off. Report coverage and selective accuracy separately from ordinary closed-set accuracy. The current validation set has only two signers and is already used for model selection, so calibration estimates are exploratory.
3. Evaluate the frozen robust checkpoints on the 302 existing held-out test clips. Report ordinary accuracy, macro-F1, per-signer and per-class results, confusion matrices and coverage if rejection is used. Compare seed-matched results against the original signer-independent baseline. Preserve baseline results.
4. Repeat the environmental protocol with the same fixed pixel transformations and the matching frozen robust feature transform. For a practical first comparison, use seed 2026 against the seed 2026 environmental baseline; if resources permit, repeat other seeds and report which conditions/seeds were run. Measure paired drops from clean and landmark tracking rates.
5. Investigate another signer-disjoint grouping selected by predeclared class coverage and size criteria, not accuracy. Retrain both baseline and robust families from scratch on the new training subset, use validation-only selection and retain separate results. With only ten annotated IDs, complete class coverage and independence constrain the design. Do not imply an independent external cohort; the same overall dataset has already been studied.

## 4. Real-time benchmark plan (not executed)

A clip classifier operating on 32 sampled frames is not inherently a real-time continuous recognizer. Webcam deployment needs a buffering/windowing and decision policy. Avoid using future frames in a live system; a bidirectional model can process the completed buffer, but cannot predict without collecting its window. Offline uniform sampling and live fixed-window sampling can also differ.

| Measure | How to report |
|---|---|
| Frame processing time | Camera acquisition and MediaPipe per-frame timings |
| Model inference time | Batch-size-one preprocessing and forward-pass timings separately |
| End-to-end latency | From sign/window capture to displayed output, including buffering and smoothing |
| Throughput | Effective processed frames/s and prediction updates/s |
| Timing distribution | Median and p95 after warm-up; specify device, threads and camera settings |
| Confidence/rejection | Coverage, accepted prediction accuracy, rejection counts |
| Webcam case study | Predeclared subset of signs, repetitions, recording conditions, ground truth and error counts |

Record CPU model, RAM, OS, Python and dependency versions. Use a fixed number of warm-up and timed iterations and report the protocol. Measure both the 141-feature baseline and 399-feature candidate if feasible. A personal webcam experiment is a single-person case study, not population-level validation. Respect privacy and avoid collecting or publishing participant imagery without consent.

## 5. Final integration and report

- Preserve Violet Voice's original model and add a versioned 95-class model adapter only after evaluation. Apply the identical offline-compatible transform and label order. Show uncertainty rather than silently converting every low-confidence prediction into speech.
- Complete a model card with intended use (isolated ISL words), datasets, splits, metrics, failure conditions, limitations and inference instructions.
- Final dissertation: introduction, literature review, dataset annotation tool, methodology, results, discussion, real-time measurements, conclusion and future work. Cite original research and dataset sources from the synopsis and verify bibliographic details before submission.
- Publish code and aggregate results only after checking license and dataset permissions. Keep raw videos, private reference images, databases and local logs outside public documentation.

## 6. Completion criteria

The research can be considered ready for final reporting when the frozen candidate has documented clean and environmental test results, the real-time latency objective has measured evidence, the prototype is reproducible, and the dissertation describes limitations honestly. An accuracy improvement is a hypothesis, not a guaranteed completion criterion; negative results are valid research outcomes.

The current baseline results already support the core distribution-shift investigation. The remaining tasks test whether the candidate improves it and whether the recognition pipeline is practical for a real-time application.
