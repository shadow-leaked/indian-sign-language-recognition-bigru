# ISL Recognition — Windows source distribution

- **Version:** 2.0.0-alpha
- **Developer and publisher:** Aribam Aditya Sharma
- **Theme:** Midnight Violet · ISL Monogram

This is a Python-based source distribution, not a signed executable, a portable Python runtime or an official installer. It preserves the existing application source and administrator-approved learning policy.

## First-time installation

1. Extract the ZIP into a writable local folder, not inside an existing installation. Do not move the folder after setup without recreating the environment and shortcuts.
2. Use Windows x64 with 64-bit Python 3.12 installed. If needed, obtain Python from its official distribution. No administrator privileges or changes to Windows security settings are required by these scripts.
3. Double-click `Install.cmd`. It creates a local `.venv_release`, installs the exact application dependency pins from the release inventory, validates imports and creates Desktop and Start Menu shortcuts. Network access to PyPI and the CPU PyTorch wheel index is needed for first-time setup; the environment previously measured about 1.8 GiB, and downloads/extraction require additional disk space. If the setup stops on a blocked library or policy error, keep the existing security settings and investigate the error.
4. Obtain the exact trusted model separately from an authorized source. Place it at `outputs/optimized/v2/full_best.pt`. The application and launcher enforce SHA-256:
   `20ff29de187fb67eb5c0fe46676b295f1289bcf212988ea42ebba4f3c7a93bf0`.
   The package does not contain model weights. A different checkpoint will not launch under this release's existing integrity policy. Do not disable or alter that policy.
5. Open ISL Recognition from the Desktop/Start Menu, or run `ISL Recognition.cmd` from the installation folder.
6. Runtime diagnostics appear in `logs/ISL_RUNTIME_*.txt`. Logs may contain local paths or errors; review them before sharing. Setup and launch do not upload any data.

## Feature availability

The existing UI, manual and experimental continuous recognition, consent-based landmark feedback, admin review, history, reports and candidate-training source are retained. Candidate fine-tuning also requires the matching original extraction report, feature arrays, training/validation split and sufficient approved feedback. Those artifacts are intentionally absent from this distribution. Existing candidate deployment restrictions are unchanged. No claim of full continuous language translation is made.

Fresh installations begin without the developer's private feedback database, PIN settings, recognition history, candidate models or datasets. Local data will be initialized by the existing application as needed. The original repository license and citation documentation are retained where tracked and available. Model/dataset redistribution permission must be established separately; this archive is a private release candidate for review, not an authorization to redistribute.

## Shortcut removal

`Remove-Shortcuts.cmd` removes only matching shortcuts for this installation. It does not remove installed packages or any application/user data. To remove an application folder manually, first back up your consented local data and reports and close the app.

## Release checks

- `SHA256SUMS.txt` records the packaged files. `Install.cmd` checks the manifest before installing dependencies. Separately verify the ZIP hash against its companion SHA-256 file from a trusted source; the hashes alone are not a digital signature.
- An existing release environment is checked, not automatically modified. If setup failed halfway, inspect the install output and recover the incomplete environment separately.
- The dependency lock is a reproducibility snapshot, not a security certification. Earlier dependency audit limitations (including the protobuf compatibility/advisory issue) still apply. Do not publish as a security-verified production build without resolving or disclosing those findings.
- Windows Smart App Control, Defender, Code Integrity, UAC and PowerShell policy are never changed by the upgrade.
- Verify manual capture, experimental continuous recognition and consented feedback submission on Windows before a public release.

## Violet Voice: offline voice output

Version 2.0.0-alpha.2. Start recognition muted; set Voice output ON to speak accepted predictions. OFF stops and mutes sound. [Speech controls](docs/guides/voice-output.md).
