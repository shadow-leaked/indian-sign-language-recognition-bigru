<!-- ISL VISUAL SUITE START -->

<div align="center">

![Desktop workflow](../assets/visual-suite/docs-guides-desktop-v2.svg)

[Home](../../README.md) · [Dataset](../../DATASET.md) · [Model](../../MODEL_CARD.md) · [Results](../results/README.md) · [Security](../../SECURITY.md) · [References](../../REFERENCES.md) · [Changes](desktop-v2-changelog.md)

</div>

<!-- ISL VISUAL SUITE END -->

# Desktop alpha setup

Use the existing verified Python 3.12 CPU ML environment `.venv` and desktop environment `.venv_app`. The latter currently references the former through a local .pth file; this is not a portable standalone installation. For a fresh setup, install the repository ML requirements with the appropriate official CPU PyTorch distribution, then install `requirements-app.txt` into the same environment or configure a separate desktop environment. Fresh installation has not been independently validated.

The trusted optimized checkpoint must be present at `outputs/optimized/v2/full_best.pt` (SHA256 `20FF29DE187FB67EB5C0FE46676B295F1289BCF212988EA42EBBA4F3C7A93BF0`). Checkpoints and dataset features are not included in Git. Fine-tuning additionally requires the original training features and split manifest. Do not download arbitrary replacement checkpoints.

Run `python -m app.main` from the project root using the configured desktop interpreter. Use `--smoke-test` for startup validation. Manual capture is the default; rolling recognition is experimental. Review feedback with the local administrator PIN. Reports are aggregate-only; candidates remain experimental.

## Security

The December 12, 2026 local audit reported protobuf 4.25.9 advisory PYSEC-2026-1805. MediaPipe 0.10.21 requires protobuf below 5, so the patched versions reported by the scanner are incompatible. Do not force an upgrade. CPU PyTorch and TorchVision were skipped by the scanner. Use trusted inputs and keep local application data private. This is not a security certification.

## Analytics

Repository maintainers can view GitHub Insights > Traffic. No third-party visitor tracker is embedded. Geographic analytics on a separate project website should be aggregate, privacy-disclosed and treated as approximate.

## Violet Voice: offline voice output

Version 2.0.0-alpha.2. Start recognition muted; set Voice output ON to speak accepted predictions. OFF stops and mutes sound. [Speech controls](voice-output.md).
