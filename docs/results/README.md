<!-- ISL VISUAL SUITE START -->

<div align="center">

![Research performance](../assets/visual-suite/docs-results-readme.svg)

[Home](../../README.md) · [Dataset](../../DATASET.md) · [Model](../../MODEL_CARD.md) · [Guide](../guides/desktop-v2.md) · [Security](../../SECURITY.md) · [References](../../REFERENCES.md) · [Changes](../guides/desktop-v2-changelog.md)

</div>

<!-- ISL VISUAL SUITE END -->

# Performance Evaluation Gallery

**Real-Time Indian Sign Language Recognition Using MediaPipe and Optimized BiGRU**

Developed by **Aribam Aditya Sharma**

> Baseline results use held-out test data. Control and optimized results use validation data. These evaluation splits must not be treated as equivalent.

---

[Baseline](#baseline-model) | [Control](#control-model) | [Optimized](#optimized-model) | [Comparison](#model-comparison)

## Baseline Model

| Metric | Result |
|---|---:|
| Evaluation split | Test |
| Samples | 116 |
| Accuracy | 85.34% |
| Macro Precision | 86.90% |
| Macro Recall | 85.42% |
| Macro F1 | 84.42% |

<details>
<summary><b>class distribution</b></summary>

![class distribution](baseline/class_distribution.png)

</details>

<details>
<summary><b>confidence distribution</b></summary>

![confidence distribution](baseline/confidence_distribution.png)

</details>

<details>
<summary><b>confidence threshold analysis</b></summary>

![confidence threshold analysis](baseline/confidence_threshold_analysis.png)

</details>

<details>
<summary><b>confused sign pairs</b></summary>

![confused sign pairs](baseline/confused_sign_pairs.png)

</details>

<details>
<summary><b>confusion matrix</b></summary>

![confusion matrix](baseline/confusion_matrix.png)

</details>

<details>
<summary><b>confusion matrix normalized</b></summary>

![confusion matrix normalized](baseline/confusion_matrix_normalized.png)

</details>

<details>
<summary><b>f1 score per class</b></summary>

![f1 score per class](baseline/f1-score_per_class.png)

</details>

<details>
<summary><b>overall performance</b></summary>

![overall performance](baseline/overall_performance.png)

</details>

<details>
<summary><b>precision per class</b></summary>

![precision per class](baseline/precision_per_class.png)

</details>

<details>
<summary><b>recall per class</b></summary>

![recall per class](baseline/recall_per_class.png)

</details>

---

## Control Model

| Metric | Result |
|---|---:|
| Evaluation split | Validation |
| Samples | 116 |
| Accuracy | 87.07% |
| Macro Precision | 89.21% |
| Macro Recall | 87.50% |
| Macro F1 | 87.57% |

<details>
<summary><b>class distribution</b></summary>

![class distribution](control/class_distribution.png)

</details>

<details>
<summary><b>confused sign pairs</b></summary>

![confused sign pairs](control/confused_sign_pairs.png)

</details>

<details>
<summary><b>confusion matrix</b></summary>

![confusion matrix](control/confusion_matrix.png)

</details>

<details>
<summary><b>confusion matrix normalized</b></summary>

![confusion matrix normalized](control/confusion_matrix_normalized.png)

</details>

<details>
<summary><b>f1 score per class</b></summary>

![f1 score per class](control/f1-score_per_class.png)

</details>

<details>
<summary><b>overall performance</b></summary>

![overall performance](control/overall_performance.png)

</details>

<details>
<summary><b>precision per class</b></summary>

![precision per class](control/precision_per_class.png)

</details>

<details>
<summary><b>recall per class</b></summary>

![recall per class](control/recall_per_class.png)

</details>

<details>
<summary><b>training curves</b></summary>

![training curves](control/training_curves.png)

</details>

---

## Optimized Model

| Metric | Result |
|---|---:|
| Evaluation split | Validation |
| Samples | 116 |
| Accuracy | 90.52% |
| Macro Precision | 92.79% |
| Macro Recall | 90.83% |
| Macro F1 | 90.60% |

<details>
<summary><b>class distribution</b></summary>

![class distribution](optimized/class_distribution.png)

</details>

<details>
<summary><b>confused sign pairs</b></summary>

![confused sign pairs](optimized/confused_sign_pairs.png)

</details>

<details>
<summary><b>confusion matrix</b></summary>

![confusion matrix](optimized/confusion_matrix.png)

</details>

<details>
<summary><b>confusion matrix normalized</b></summary>

![confusion matrix normalized](optimized/confusion_matrix_normalized.png)

</details>

<details>
<summary><b>f1 score per class</b></summary>

![f1 score per class](optimized/f1-score_per_class.png)

</details>

<details>
<summary><b>overall performance</b></summary>

![overall performance](optimized/overall_performance.png)

</details>

<details>
<summary><b>precision per class</b></summary>

![precision per class](optimized/precision_per_class.png)

</details>

<details>
<summary><b>recall per class</b></summary>

![recall per class](optimized/recall_per_class.png)

</details>

<details>
<summary><b>training curves</b></summary>

![training curves](optimized/training_curves.png)

</details>

---

## Model Comparison

Results unavailable.

---

[Return to main project](../../README.md)
