# Experimental results and analysis

[← Project overview](PROJECT_PROGRESS.md) · [Methodology](METHODOLOGY.md) · [Roadmap →](ROADMAP.md)

**Data snapshot: 26 December 2026.** This report uses the actual supplied CSV summaries, extraction report and result archive. All new results shown here distinguish **test** from **validation**. Percentages are rounded from full precision; differences are computed before rounding. Mean ± SD is sample standard deviation over three training runs with the same partitions, not a confidence interval.

## 1. Baseline: signer distribution shift (test)

The original 40-class model was previously reported at 87.93% test accuracy and 85.51% macro-F1 on 116 clips. It is historical context only; the expanded 95-class models use a different vocabulary and sample size. Compare the two expanded protocols with each other, not directly with the 40-class result.

![Baseline three seeds](assets/baseline_seeds.png)

| Seed | Video accuracy | Video macro-F1 | Signer accuracy | Signer macro-F1 | Accuracy gap (pp) |
| --- | --- | --- | --- | --- | --- |
| seed2026 | 85.76% | 84.92% | 44.37% | 37.49% | 41.39 |
| seed2027 | 83.11% | 82.22% | 37.75% | 33.23% | 45.36 |
| seed2028 | 87.09% | 86.27% | 50.99% | 43.94% | 36.09 |

| Metric (%) | Video-level mean ± SD | Signer-independent mean ± SD |
| --- | --- | --- |
| Accuracy | 85.32 ± 2.02 | 44.37 ± 6.62 |
| MacroF1 | 84.47 ± 2.06 | 38.22 ± 5.39 |
| Precision | 87.18 ± 2.01 | 39.81 ± 5.69 |
| Recall | 85.23 ± 2.09 | 43.04 ± 6.19 |

The mean accuracy gap is 40.95 percentage points, and mean macro-F1 gap is 46.25 points. The signer-disjoint test scores are consistently lower and more variable over the three initializations. This supports the motivation of evaluating unseen signers. It does not prove that signer identity alone explains the gap, since the individual test clips differ and only one signer partition was tested.

## 2. Learning curves and checkpoint selection

![Validation macro-F1 curves](assets/learning_curves.png)

| Seed 2026 | Video-level | Signer-independent |
|---|---:|---:|
| Best epoch | 54 | 56 |
| Final training epoch | 69 | 71 |
| Best validation accuracy | 83.96% | 60.75% |
| Best validation macro-F1 | 82.68% | 56.06% |
| Test accuracy | 85.76% | 44.37% |
| Test macro-F1 | 84.92% | 37.49% |
| Correct test predictions | 259/302 | 134/302 |

The unseen-signer validation curve plateaus despite falling training loss. This is consistent with an overfitting/generalisation gap. Validation and test involve different signers; the validation score is not a substitute for the held-out test result.

## 3. Environmental and combined shifts (test, seed 2026)

![Environmental accuracy](assets/environment_accuracy.png)

| Condition | Video accuracy | Video F1 | Signer accuracy | Signer F1 | Video drop (pp) | Signer drop (pp) |
| --- | --- | --- | --- | --- | --- | --- |
| Clean | 85.76% | 84.92% | 44.37% | 37.49% | 0.00 | 0.00 |
| Low Brightness | 80.13% | 78.88% | 39.40% | 33.51% | 5.63 | 4.97 |
| High Brightness | 85.10% | 84.56% | 44.37% | 37.28% | 0.66 | 0.00 |
| Gaussian Blur | 35.10% | 34.47% | 24.50% | 17.15% | 50.66 | 19.87 |
| Low Resolution | 36.75% | 35.34% | 29.47% | 23.83% | 49.01 | 14.90 |
| Gaussian Noise | 73.18% | 71.78% | 39.74% | 32.69% | 12.58 | 4.64 |

**Reading the result:** blur and low resolution are the most damaging of the tested settings. The clean video-level accuracy of 85.76% versus unseen-signer blur accuracy of 24.50% yields a 61.26-point observed difference. This is a combined comparison, not a causal decomposition. The lower clean starting point for the signer-independent model means a smaller absolute drop does not necessarily imply higher robustness. Within-model drops are paired comparisons on the same clips.

All 12 condition/protocol rows contain 302 predictions; 3,624 evaluations total. The environment completion manifest records all six conditions; the failure report has no data rows. The clean feature mean absolute difference is 0 and clean prediction agreement is 100% for both models. These are important implementation sanity checks. They are not claims of perfect model accuracy.

## 4. Landmark tracking under stress

![Detection rates for hands and pose](assets/landmark_detection.png)

| Condition | Left hand | Right hand | Pose |
| --- | --- | --- | --- |
| Clean | 82.58% | 70.40% | 99.92% |
| Low Brightness | 81.20% | 65.71% | 99.76% |
| High Brightness | 82.48% | 71.45% | 99.97% |
| Gaussian Blur | 50.76% | 39.50% | 99.79% |
| Low Resolution | 46.60% | 41.00% | 99.77% |
| Gaussian Noise | 74.54% | 62.18% | 99.82% |

Loss of hand tracking under blur and low resolution offers a plausible explanation for the sharp recognition degradation: the classifier receives less information on hand shape and motion. Pose remains near 100%. This is an association, not a measured causal contribution; a controlled missing-landmark ablation would be needed to quantify it. Detection rates measure frame-level tracking, not recognition accuracy.

## 5. Error analysis (seed 2026 test)

![Per-signer accuracy](assets/per_signer.png)

| Signer ID | Clips | Observed classes | Accuracy | Macro-F1 (observed classes) |
| --- | --- | --- | --- | --- |
| S005 | 51 | 17 | 58.82% | 61.06% |
| S008 | 33 | 11 | 18.18% | 20.91% |
| S011 | 218 | 67 | 44.95% | 38.10% |

| Class recall | Video-level classes | Signer-independent classes |
| --- | --- | --- |
| Perfect (1) | 63 | 26 |
| Partial (0–1, exclusive) | 31 | 28 |
| Zero | 1 | 41 |

S008 has particularly low observed accuracy, but each signer covers a different subset of words and number of clips. Individual differences cannot be attributed to signing style alone. Most test classes have only three or four examples; perfect recall or F1 for such classes is not strong evidence of deployment reliability.

## 6. Improved model ablation (validation, seed 2026)

![Ablation results](assets/ablation.png)

| Variant | Accuracy | Macro-F1 | Best epoch | Parameters |
| --- | --- | --- | --- | --- |
| Original | 60.75% | 56.06% | 56 | 332831 |
| control | 60.75% | 53.15% | 22 | 332831 |
| handshape | 60.07% | 55.54% | 14 | 401951 |
| motion | 70.31% | 65.48% | 27 | 481439 |
| robust | 70.31% | 66.35% | 54 | 481439 |

Adding hand-relative features alone did not improve accuracy over the control. Motion produced the largest incremental macro-F1 increase among the improved variants in this seed. Robust augmentation added a smaller F1 benefit without increasing parameter count. The original-to-control comparison includes changes in normalization and training implementation; it is not an isolated proof of the effect of normalization. The larger handshape and motion representations also increase capacity.

## 7. Latest results: improved candidate reproducibility (validation)

![Improved variants over three seeds](assets/robust_seeds.png)

| Seed | Motion accuracy | Motion F1 | Robust accuracy | Robust F1 | Robust − motion F1 (pp) |
| --- | --- | --- | --- | --- | --- |
| 2026 | 70.31% | 65.48% | 70.31% | 66.35% | +0.87 |
| 2027 | 66.89% | 62.54% | 69.28% | 64.70% | +2.15 |
| 2028 | 64.85% | 59.90% | 65.19% | 61.34% | +1.44 |

| Metric (%) | Motion mean ± SD | Robust mean ± SD |
| --- | --- | --- |
| Accuracy | 67.35 ± 2.76 | 68.26 ± 2.71 |
| MacroF1 | 62.64 ± 2.79 | 64.13 ± 2.55 |
| Precision | 65.11 ± 1.85 | 66.88 ± 1.88 |
| Recall | 67.98 ± 2.81 | 68.86 ± 2.68 |

The robust variant has the highest mean validation macro-F1 (64.13%) and leads motion on all three matching seeds. Mean F1 gain is 1.49 pp, mean accuracy gain 0.91 pp, with comparable variability. This is sufficient to nominate **robust** for the next evaluation stage under the chosen validation criterion. Three runs on a shared validation set are not sufficient to claim statistical significance or superiority on unseen test signers. Both improved variants remain unevaluated on test in the supplied results.

## 8. Evidence and limitations

Included machine-readable summaries: [baseline seed metrics](baseline_seed_metrics.csv), [environmental metrics](environment_summary.csv), [improved validation seed metrics](robust_validation_seed_metrics.csv). Scores in the charts are generated from these inputs or the baseline training histories and per-signer reports in the supplied results archive. No synthetic numeric research results are used. The Signer Studio demo screenshots in this documentation are synthetic interface examples, not research evidence.

Remaining limitations: one signer grouping; manually annotated signer IDs; no independent external dataset; small and imbalanced signer/class support; test already examined for baseline development; fixed perturbation severity and seed; no improved-model test or latency measurements yet. Results on additional signer partitions and a future webcam case study will be useful, but cannot retroactively make the inspected test set untouched.

Continue to [the roadmap](ROADMAP.md).
