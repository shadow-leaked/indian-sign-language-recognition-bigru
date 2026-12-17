# Technical overview

[Project overview](../README.md) · [Voice output](guides/voice-output.md)

ISL Recognition 2.0.0-alpha.2 (Violet Voice) is a Windows desktop research prototype by Aribam Aditya Sharma.

## Components

| Layer | Implementation |
|---|---|
| Presentation | PySide6, QML/Qt Quick, light and Midnight Violet dark themes |
| Orchestration | Python QObject properties, slots and signals; camera worker thread |
| Vision | OpenCV (capture and RGB conversion), MediaPipe Holistic (landmarks) |
| Inference | PyTorch CPU, frozen BiGRU, normalization fitted from training data |
| Output | Text, confidence and optional local SAPI text-to-speech |
| Persistence | SQLite consented feedback; local settings and agreement receipt |
| Review and training | Local administrator PIN; quality checks; subprocess candidate fine-tuning |
| Reporting | Runtime telemetry; aggregate CSV/JSON/PDF exports |
| Versioning | Central `app/metadata.py` for app version; separate model identity |
| Distribution | Windows source launcher; GitHub checks and manually applied updates |

## Feature representation

Each clip is resampled to 32 frames. Each frame has 126 coordinates from two hands (21 landmarks × 3 axes × 2), 12 upper-body coordinates (six pose landmarks × 2 axes) and three binary presence indicators. Shoulder-centered scaling reduces sensitivity to image translation and scale; missing features use zeros. The first 138 features are standardized using nonzero training values. The input shape is (32, 141); batched inference is (N, 32, 141).

The 2-layer BiGRU produces 192-dimensional outputs per timestep. Mean pooling aggregates the 32 outputs. Layer normalization, linear projection, ReLU, dropout and a final 40-way classifier produce logits; softmax scores are shown for the selected class. The 0.75 threshold is experimental. It is not a calibrated certainty guarantee. See the research metrics in the README.

## Feedback safety

Recognition does not automatically train. For manual captures users may confirm/correct with explicit consent. The database contains normalized landmarks, not saved camera images. Review, sample quality and duplicate checks gate approved examples. Candidate training uses original training replay data and approved samples; candidate validation does not replace the hash-verified active model. The current app has no automatic candidate deployment. The test split is held out from training and tuning.

## Version and speech

The version and release name are supplied by application metadata. The speech controller uses Qt's SAPI backend on the GUI event loop. The default OFF state gates both auto and manual speech; OFF calls the engine stop method. No dependency or checkpoint changes were needed. A failed speech engine does not prevent text recognition. All speech is English sign-label readout, not ISL sentence translation.
