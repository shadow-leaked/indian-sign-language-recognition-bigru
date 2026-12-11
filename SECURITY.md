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
