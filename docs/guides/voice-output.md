# Voice output — Violet Voice

**ISL Recognition 2.0.0-alpha.2** · Windows source edition

[Project overview](../../README.md)

| Control | Effect |
|---|---|
| Voice output OFF | Default at startup. No automatic or manual audio. Recognition and review remain available. |
| Voice output ON | Speaks each new accepted result, in either recognition mode. No retroactive playback of the previous result. |
| Repeat sign aloud | Replays the currently accepted label while voice output is enabled. |
| Stop speech | Interrupts the current utterance without changing the ON/OFF switch. A later accepted result can speak. |
| Voice, speed, volume | Settings page; saved locally. |

Enable Voice output above the camera preview. If the engine is unavailable, it remains disabled and recognition works in text mode. Choose an installed English voice under Settings. The app uses Qt TextToSpeech's SAPI engine and does not require microphone permission or a cloud speech API.

Manual capture starts and finishes with Capture sign. Continuous mode samples rolling windows; the same accepted label does not repeat until the prediction changes or an uncertain/absent result resets the sequence. Low confidence (below 0.75), insufficient landmarks and invalid labels do not trigger speech. This is word-level audio, not sentence translation.

## Troubleshooting

- No audio: check Windows output device, system volume, the ON/OFF switch, speech volume and installed voices.
- Grey switch: engine unavailable or failed. Keep recognition in text mode; inspect runtime logs and repair the compatible Qt installation if needed.
- No speech for a sign: check whether the displayed score meets the experimental acceptance threshold. Do not lower it solely to make audio trigger.
- Wrong spoken word: review the prediction and give feedback with consent. Speech reads the model's accepted label; it does not verify semantic correctness.
- Disconnecting from the internet should not affect local SAPI playback, once dependencies and the model are available.
