<!-- ISL VISUAL SUITE START -->

<div align="center">

![Privacy & security](docs/assets/visual-suite/security.svg)

[Home](README.md) · [Dataset](DATASET.md) · [Model](MODEL_CARD.md) · [Results](docs/results/README.md) · [Guide](docs/guides/desktop-v2.md) · [References](REFERENCES.md) · [Changes](docs/guides/desktop-v2-changelog.md)

</div>

<!-- ISL VISUAL SUITE END -->

# Security Policy

## Project Status

This repository contains an experimental academic implementation
of Indian Sign Language recognition using MediaPipe and BiGRU.

It is not intended for security-critical or production deployment
without further validation.

## Security Practices

- Restricted PyTorch checkpoint loading using weights_only=True.
- CPU-based model execution.
- Raw datasets and trained checkpoints excluded from Git.
- Local diagnostic logs and private directories excluded.
- Repository-relative source paths.
- Dependency vulnerability scanning.
- GitHub email privacy protection.

## Known Dependency Limitation

MediaPipe 0.10.21 requires protobuf >=4.25.3 and <5.

The dependency audit reported advisory PYSEC-2026-1805
against protobuf 4.25.9.

The reported patched versions are outside the supported
protobuf range of the current MediaPipe release.

A compatible dependency migration requires further testing.
Do not process untrusted inputs or deploy this experimental
implementation in security-sensitive environments.

## Model Checkpoints

Only load checkpoints obtained from trusted sources.

Restricted deserialization reduces risk but does not provide
a complete security sandbox.

## Reporting a Vulnerability

Please use GitHub private vulnerability reporting if enabled.

Avoid publishing credentials, private data, or sensitive
exploit details in public issues.

## Maintainer

Aribam Aditya Sharma

GitHub: https://github.com/shadow-leaked

## Disclaimer

Security scanning does not guarantee the absence of vulnerabilities.
The software is provided under the MIT License without warranty.

## Desktop v2.0.0-alpha security limitations

- This release is experimental research software.
- Protobuf 4.25.9 retains advisory PYSEC-2026-1805 because
  MediaPipe 0.10.21 requires protobuf below version 5.
- PyTorch and TorchVision CPU builds were not covered by
  the dependency scanner.
- Only trusted datasets and model checkpoints should be used.
- Local administrator PIN protection is not an operating
  system security boundary.
- Candidate models are not automatically deployed.
- Independent signer-disjoint evaluation, complete functional
  validation and actual fine-tuning remain outstanding.
- The source scan reported 23 low-severity findings and
  no medium- or high-severity findings.
- Automated checks do not guarantee complete security.
