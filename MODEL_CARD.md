<!-- ISL VISUAL SUITE START -->

<div align="center">

![Bidirectional GRU](docs/assets/visual-suite/model_card.svg)

[Home](README.md) · [Dataset](DATASET.md) · [Results](docs/results/README.md) · [Guide](docs/guides/desktop-v2.md) · [Security](SECURITY.md) · [References](REFERENCES.md) · [Changes](docs/guides/desktop-v2-changelog.md)

</div>

<!-- ISL VISUAL SUITE END -->

# Model Card

## Model Identity

- Developer: Aribam Aditya Sharma
- Architecture: Bidirectional GRU
- Framework: PyTorch
- Task: Isolated Indian Sign Language recognition
- Dataset: Selected INCLUDE subset
- Status: Research prototype

## Input and Output

Input: 32 frames with 141 features per frame.

Output: Classification logits for 40 isolated sign classes.

## Architecture

- Two bidirectional GRU layers
- Hidden size: 96 per direction
- Temporal mean pooling
- Layer normalization
- Fully connected classification head
- Dropout: 0.15

## Evaluation

| Metric | Baseline |
|---|---:|
| Accuracy | 85.34% |
| Macro precision | 86.90% |
| Macro recall | 85.42% |
| Macro F1 | 84.42% |

Evaluation consists of 116 held-out videos.

Signer-disjoint evaluation has not been verified.

## Intended Use

- Academic research
- Computer vision experimentation
- Isolated sign classification
- Assistive technology prototyping

## Out-of-Scope Use

- Complete sign-language translation
- Critical communication without human verification
- Unverified medical or emergency communication
- Claims of universal signer-independent recognition

## Known Limitations

The model uses a limited vocabulary and a small selected dataset.

Performance may degrade under unseen signing styles, occlusion,
tracking failures and environmental variation.

Softmax confidence does not establish calibrated probability.

## Optimized Model

Controlled optimization experiments investigate data augmentation,
adaptive learning rates, early stopping and validation macro F1
checkpoint selection.

Final optimized performance is pending verification.

## Data Attribution

See DATASET.md and REFERENCES.md.

## Model Distribution

Model checkpoints are not currently distributed with the repository.
