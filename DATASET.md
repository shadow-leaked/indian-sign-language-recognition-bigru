<!-- ISL VISUAL SUITE START -->

<div align="center">

![Dataset & vocabulary](docs/assets/visual-suite/dataset.svg)

[Home](README.md) · [Model](MODEL_CARD.md) · [Results](docs/results/README.md) · [Guide](docs/guides/desktop-v2.md) · [Security](SECURITY.md) · [References](REFERENCES.md) · [Changes](docs/guides/desktop-v2-changelog.md)

</div>

<!-- ISL VISUAL SUITE END -->

# Dataset Attribution and Documentation

## INCLUDE Dataset

**Full name:** INCLUDE: A Large Scale Dataset for Indian Sign Language Recognition

**Authors:**
- Advaith Sridhar
- Rohith Gandhi Ganesan
- Pratyush Kumar
- Mitesh Khapra

**Publication:** Proceedings of the 28th ACM International Conference on Multimedia, 2020.

**Pages:** 1366-1375

**DOI:** https://doi.org/10.1145/3394171.3413528

### Official resources

- [Official GitHub repository](https://github.com/AI4Bharat/INCLUDE)
- [Official Hugging Face dataset](https://huggingface.co/datasets/ai4bharat/INCLUDE)
- [Research publication](https://doi.org/10.1145/3394171.3413528)

## Dataset subset used in this project

| Property | Value |
|---|---:|
| Selected videos | 800 |
| Sign classes | 40 |
| Training videos | 568 |
| Validation videos | 116 |
| Test videos | 116 |
| Frames per sequence | 32 |
| Features per frame | 141 |

The project uses a locally selected subset of INCLUDE rather than
the complete original benchmark.

The local stratified split is not verified to be signer-disjoint
and should not be directly compared with the official benchmark
without accounting for differences in evaluation protocols.

## Data processing

1. Select the required isolated sign classes.
2. Extract hand and upper-body landmarks using MediaPipe Holistic.
3. Sample each video into a fixed 32-frame sequence.
4. Construct a 141-dimensional feature vector per frame.
5. Preserve detection indicators and missing-coordinate conventions.
6. Compute normalization statistics using training data only.
7. Train and evaluate the BiGRU classifier.

## Data availability and ethical use

Raw INCLUDE videos, extracted landmark arrays and trained model
checkpoints are not distributed through this repository.

Users must obtain the dataset through its official distribution
and comply with the applicable dataset terms.

The dataset contains recordings of real individuals. Their privacy,
dignity and rights must be respected.

This project does not claim ownership of the INCLUDE dataset.

## Citation

```bibtex
@inproceedings{sridhar2020include,
  author = {Sridhar, Advaith and Ganesan, Rohith Gandhi
            and Kumar, Pratyush and Khapra, Mitesh},
  title = {INCLUDE: A Large Scale Dataset for Indian Sign Language Recognition},
  booktitle = {Proceedings of the 28th ACM International Conference on Multimedia},
  year = {2020},
  pages = {1366--1375},
  publisher = {Association for Computing Machinery},
  doi = {10.1145/3394171.3413528}
}
```

## Project developer

Aribam Aditya Sharma

The project-specific implementation, experiments and documentation
are separate from the original INCLUDE dataset and its authorship.
