
# ISL Signer Studio

**Version:** 5.7 — manual signer annotation, dataset auditing and research preparation

**Type:** Offline Python desktop research utility

**Origin:** Developed alongside the [Indian Sign Language Recognition BiGRU project](https://github.com/shadow-leaked/indian-sign-language-recognition-bigru) for the MCA research study *Real-Time Indian Sign Language Recognition Under Signer and Environmental Distribution Shifts*.

ISL Signer Studio helps a researcher assign persistent, anonymous signer IDs to isolated sign-language videos. It keeps the original videos unchanged, saves progress between sessions, provides face-reference thumbnails for manual review, and exports annotations for later signer-disjoint machine-learning experiments. It is a separate research tool, not a sign-language recognizer or a trained BiGRU model.

## Visual tour

![Signer Studio V5.7 showing the video queue, video player, live review and signer grid](assets/workspace.png)

*Actual application screenshot, captured in a Linux graphical test environment at 1480 × 1100. The nine sample clips and six illustrated face references are synthetic fixtures, not real participants. Neural models were not installed; the live review correctly reports an unavailable score. Windows rendering may differ.*

| Workspace area | Purpose |
|---|---|
| Fixed top strip | Reload source changes, view a single warning and dismiss it without modal interruptions |
| Progress row | Check completed, pending and uncertain clips |
| Left | Search/filter the video queue and jump to pending work |
| Centre | Inspect clips, seek, select annotation actions and review the selected reference |
| Right | View registered faces, choose IDs, edit keys and manage signers |
| Scrollbars | Reach controls outside the viewport and independently scroll the gallery and queue |

**Quick navigation:** [Architecture](#3-technology-and-architecture) · [Workspace](#5-workspace-and-normal-workflow) · [Keyboard shortcuts](#6-custom-signer-keyboard-shortcuts-v56) · [Signer management](#7-signer-management-and-annotation-integrity) · [Reference review](#8-reference-review-and-limitations) · [Backup and reload](#9-persistence-backup-and-reload) · [Install upgrade](#11-existing-project-upgrade-v56-to-v57)

## 1. Why this software was created

A video-level train/validation/test split does not establish that people appearing in training are absent from testing. If the same signer appears in multiple partitions, a model may benefit from signer-specific characteristics. Signer IDs are needed to audit such overlap and construct group-based evaluation partitions.

The original recognition project used a reported subset of 800 videos covering 40 signs. The locally available selected INCLUDE collection was subsequently inventoried as 1,638 video paths, 95 class folders (category/class pairs) and eight categories. These are the reported local inventory counts, not the size of the entire public INCLUDE dataset. The annotation tool does not cap the dataset at either size. It recursively discovers supported video files.

The tool prepares the metadata for a signer-independent experiment. It does **not** prove signer independence, generate validated identities, train the recognition model, or establish environmental robustness by itself. The researcher must review uncertain identities, check class coverage, construct disjoint partitions, retrain and evaluate separately.

## 2. Feature overview

| Area | Implemented functionality |
|---|---|
| Dataset discovery | Recursive scan, natural sorting, video path uniqueness checks, optional inventory cross-check |
| Media support | MOV, MP4, AVI, MKV, WEBM, M4V, MPEG, MPG discovery; actual decoding depends on OpenCV and codecs |
| Video queue | Search by path or assigned signer; filter by category or status; previous/next, next pending |
| Video player | OpenCV playback, pause, seek, loop and speed control; original decoded frame retained for crop review |
| Registration | Create anonymous sequential ID; confirm face crop and review existing references before committing |
| Crop workflow | YuNet detector when available; Haar frontal/profile fallback; manual rectangle selection and multiple-face review |
| Reference gallery | Persistent face thumbnails, assigned-video counts, responsive grid/list, search, selected card highlight and auto-scroll |
| Reference management | Open source video, replace reference using a video assigned to that signer; missing or stale reference indication |
| Duplicate review | Exact source-video and identical-crop checks; optional local reference comparison; explicit user confirmation or cancel |
| Similarity review | Read-only comparison of current crop or selected reference; optional YuNet/SFace cosine scores; advisory only |
| Live assignment review | Periodic scan of current frame when enabled; selected reference and up to two alternatives; mismatch, ambiguity and unavailable-result warnings |
| Signer shortcuts | Stable editable keys; first nine default bindings; collision confirmation, clear binding, persistent display on cards |
| Signer management | Merge duplicate IDs, retire/delete ID, return deleted signer's videos to pending, management audit trail |
| Annotation status | Pending, assigned and uncertain; correct prior assignments and undo recent ordinary assignment actions |
| Persistence | SQLite transactions, last video, shortcut mapping, thumbnail blobs and history |
| Backups | Automatic startup/close backups, manual backup, pre-management backup, verified pre-reload snapshots |
| Source reload | Detect saved source edits; Ctrl+R validates syntax, verifies backup and relaunches with UI state restoration |
| Export | Full CSV including pending and uncertain records, with relative video paths; no embedded face images |
| Notification handling | One fixed, dismissible notice; repeated callback errors counted and rate-limited in the log; automatic scanning pauses after a GUI callback error; explicit safety confirmations retained |
| Diagnostics | Dataset discovery check, dependency/model loading check, first-video decode check and local log |

## 3. Technology and architecture

- Python 3.11 or 3.12 recommended for the pinned dependencies.
- Tkinter and ttk: desktop interface (included in a normal Windows Python installation).
- OpenCV: video decoding and playback, face detection, optional model inference.
- Pillow: image previews, JPEG reference encoding and thumbnails.
- NumPy: image arrays and optional vector comparison.
- SQLite: embedded local annotation database, atomic updates and backup API.
- A single background worker handles optional comparison tasks, while Tkinter UI and database operations remain on the main thread.

```mermaid
flowchart TD
    A[Local video dataset] --> B[Recursive scanner and class parser]
    B --> C[Ordered video queue]
    C --> D[OpenCV video player]
    D --> E[Manual signer selection or registration]
    E --> F[Crop preview and reference review]
    F --> G[Explicit user confirmation]
    G --> H[(SQLite workspace)]
    H --> I[Signer gallery and shortcuts]
    H --> J[Progress and recovery]
    H --> K[CSV export]
    K --> L[Separate dataset audit and signer-disjoint split]
```

### Source layout

```text
isl-signer-studio/
  signer_studio.py           # consolidated V5.7 application
  Launch.cmd                 # standalone Windows launcher
  Download-models.ps1        # optional model download helper
  requirements.txt          # runtime dependencies
  README.md                 # this documentation
  CHANGELOG.md              # development history
  .gitignore                # protects common local artifacts
  docs/assets/              # six actual synthetic-demo GUI screenshots
  tests/
    test_shortcuts.py       # automated database/shortcut tests
```

The application source is consolidated to make distribution simple. The existing recognition repository can keep the same file under `tools/Signer_Studio_v5/`. Runtime data and model files are deliberately excluded from the distributed source archive.

## 4. Installation (standalone repository, Windows)

Extract the archive into a separate directory, or clone your published source repository. Open PowerShell in that directory. Use a dedicated environment to avoid conflicts with MediaPipe/PyTorch installations.

```powershell
py -3.12 -m venv .venv-signer
.\.venv-signer\Scripts\python.exe -m pip install --upgrade pip
.\.venv-signer\Scripts\python.exe -m pip install -r .\requirements.txt
.\.venv-signer\Scripts\python.exe -c "import cv2, PIL, tkinter; print(cv2.__version__); print(hasattr(cv2, 'CascadeClassifier'))"
```

If `py -3.12` is unavailable, install a compatible Python or use its full executable path. Install only one OpenCV wheel variant per environment. Tkinter is provided by Python, not by pip. If OpenCV imports without `CascadeClassifier`, check `cv2.__file__` and the installed OpenCV packages in this environment.

### Dataset structure

The current scanner expects INCLUDE-style numbered class directories. The directory immediately above the nearest numbered class folder becomes the category. An `Extra` subdirectory below a numbered class folder is supported. Nested category directories are supported. A malformed path without a numbered class directory produces an explicit error rather than guessing its class.

```text
D:\ExampleDataset\
  Animals_1of2\Animals\1. Dog\clip_01.MOV
  Animals_1of2\Animals\1. Dog\Extra\clip_02.mp4
  Colours\1. Red\clip_03.MOV
```

The source supports `--dataset`, `--db` and optional `--inventory`. Use a distinct database for each dataset. A moved dataset can be opened with its new root, provided the relative paths and dataset root name remain consistent. The app is not a general label-format importer; arbitrary layouts need adaptation.

```powershell
$dataset = 'D:\YourDataset\INCLUDE_Selected'
$db = Join-Path $PWD 'annotations_v4\signer_annotations.db'
.\.venv-signer\Scripts\python.exe .\signer_studio.py --dataset $dataset --db $db --check
.\.venv-signer\Scripts\python.exe .\signer_studio.py --dataset $dataset --db $db
```

`--check` reports the scan totals, optional inventory discrepancies, model loading status and first-video decoding. It is not an exhaustive video integrity test. An inventory CSV is not mandatory; when provided it requires a `FullName` column and is used to cross-check paths, not as the sole source of the queue.

### Optional neural model files

Before enabling any biometric reference comparison, confirm the dataset terms and participant permissions permit it. Manual signer annotation and crop review do not require the neural models. If authorized, the included download script retrieves the existing optional OpenCV Zoo model files from upstream. Review the upstream licenses before downloading or redistributing them. Do not commit models or participant data to the repository.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Download-models.ps1
```

- YuNet (`face_detection_yunet_2023mar.onnx`): face location and landmarks.
- SFace (`face_recognition_sface_2021dec.onnx`): optional local reference comparison.

Upstream: [OpenCV Zoo](https://github.com/opencv/opencv_zoo). The models are not included or validated by this release. If a model fails to load, see the diagnostic output and `studio.log`; the manual review path remains available. A cosine score is not an identity probability and is not calibrated for this dataset. No automatic assignment or merge is performed from model results.

## 5. Workspace and normal workflow

The top area contains dataset progress, backup/export controls and source-reload status. The left panel contains the searchable video queue. The center contains the player, current file, annotation actions and live review. The right panel contains registration, reference review, the searchable signer gallery and selected-signer management controls. Full-window vertical and horizontal scrollbars supplement the independent queue and gallery scrollbars.

1. Open the next pending video and inspect it.
2. For a known signer, click their gallery card or press their assigned key. The gallery scrolls to the selection and highlights it.
3. For a new signer, use **New signer** (`N`), confirm or manually adjust the face crop, review existing references and choose whether to create, reuse an ID or cancel. Creating a new ID saves the reference and current assignment together.
4. For an existing signer, check the current clip and reference, then press Enter / Save & next. A changed assignment or unavailable/ambiguous comparison may require additional confirmation.
5. Use **Mark uncertain** rather than guessing when the evidence is insufficient. Review uncertain clips later.
6. Close normally whenever needed. Confirmed assignments are committed immediately and the last opened clip is restored on reopen.

### Registration and crop confirmation

![Crop confirmation dialog showing a selected face region and continue button](assets/registration.png)

*Actual crop confirmation window with a synthetic illustration. Adjust the crop as required before proceeding. No registration is committed until the final confirmation.*

```mermaid
flowchart TD
    A[Open a pending clip] --> B{Signer already registered?}
    B -->|Yes| C[Select card or assigned key]
    C --> D[Review current clip and reference]
    D --> E{Explicit Save and next}
    B -->|No or unsure| F[New signer and crop confirmation]
    F --> G[Review existing references]
    G -->|Reuse ID| H[Confirm existing ID]
    G -->|Create separately| I[Confirm new ID and crop]
    G -->|Cancel| J[No changes]
    E --> K[(Saved annotation)]
    H --> K
    I --> K
    K --> L[Next pending video]
```

## 6. Custom signer keyboard shortcuts (V5.6)

![Signer shortcut editor with selected face, key selector, Cancel and Save shortcut](assets/shortcut.png)

*Actual shortcut editor. Selecting a key is distinct from saving a video assignment.*


Earlier versions selected the first nine active signers by their current order. This made the meaning of a number potentially change after deleting or merging a signer. V5.6 stores an explicit key-to-ID mapping inside SQLite `meta`, under `signer_shortcuts_v1`.

- On first launch with a legacy database, keys `1` through `9` are assigned to the first nine active IDs in the existing stable ID order.
- Newly registered IDs receive the first unused key from `1` through `9`, if one is free. Additional IDs can be assigned keys manually.
- Select any active signer and click **Shortcut…**, or press `Ctrl+K`. Choose a digit `0–9`, or a letter `A–Z` except `N` and `U`, which are reserved for annotation actions. There are 34 available single-key bindings.
- The chosen key is displayed on its gallery card and in the selection label.
- One key belongs to at most one signer and each signer has at most one key. If the chosen key is already occupied, a confirmation dialog allows moving it to the selected signer or cancelling. Moving a key does not move any video assignments.
- Choose `None` to clear a binding. Key settings are not included in the research CSV, but are included in database backups.
- Selecting via a key does not assign a video; Enter is still required. Text-entry focus suppresses ordinary annotation shortcuts; click the player or gallery if you have been typing a filter.
- When merging, the destination keeps its own key; if it has no key, the source key transfers. When retiring/deleting an ID, its key is released. Other bindings remain stable.

| Key | Action |
|---|---|
| Assigned digit or letter | Select signer and reveal their card |
| Enter | Save selected assignment and advance; confirmation when required |
| Ctrl+K | Edit selected signer's key |
| N | Register new signer |
| U | Mark uncertain |
| Space | Play/pause |
| Left / Right | Previous / next video (outside editable/native queue controls) |
| Ctrl+M | Open current-frame comparison workspace |
| Ctrl+Z | Undo ordinary assignment since latest management boundary |
| Ctrl+S | Save database backup |
| Ctrl+E | Export CSV |
| Ctrl+R | Safe source reload |
| Esc | Cancel applicable dialogs |

## 7. Signer management and annotation integrity

![Merge dialog showing source signer and destination choices](assets/merge.png)

*Actual merge dialog. V5.7 reserves its bottom action row before the scrolling choices to keep Cancel and Merge reachable.*

```mermaid
flowchart LR
    A[Source ID] --> B{Explicit management action}
    B -->|Merge| C[Transfer assigned videos to retained ID]
    B -->|Delete| D[Return videos to Pending]
    B -->|Cancel| E[No database change]
    C --> F[Retire source ID]
    D --> F
    F --> G[Refresh gallery and counts]
    P[Backup before management] -.-> B
```


**Merge:** select the source signer, click Merge, choose the ID to retain and confirm. All assigned video rows transfer to the destination. The source ID is retired, not reused. The retained reference is preserved; a valid source reference can be inherited if the destination lacks one. A backup is created before the operation, and the operation is recorded in the audit table.

**Delete:** select a signer and click Delete. Confirmation retires the signer ID, removes its active thumbnail and returns its videos to pending. No original video is deleted, moved or renamed. Backups may retain historical references. Retired IDs remain in the audit database to preserve identifier meaning.

**Correct:** open an assigned video and select a different signer; confirm replacing the prior assignment. Clear assignment returns it to pending. Mark uncertain deliberately removes an assignment. Reference crops whose source clip is reassigned are marked for review. Replace a reference only with an appropriate confirmed clip assigned to that signer.

Ordinary undo restores the previous status and signer for one assignment; it cannot cross merge/delete boundaries. Restore a pre-operation backup if a management operation must be reversed, understanding that later changes will be lost.

## 8. Reference review and limitations

![Read-only comparison workspace showing reference table and side-by-side synthetic references](assets/comparison.png)

*Actual comparison workspace without neural models. Unavailable scores are intentionally shown as dashes/Not scored, not invented values.*


The existing optional similarity features use local visual references, not real names. Exact duplicate checks catch a reused source video or identical encoded crop. Different recordings of the same person need manual review and may not trigger those checks. The optional neural comparison workspace displays raw cosine scores and the live panel uses advisory warnings. A warning can be cancelled or explicitly overridden; an above-threshold score does not prove identity. Poor illumination, occlusion, pose, multiple faces, invalid references and missing models can make comparison unavailable. The background worker and cached references reduce repeated processing; stale results are invalidated on video/selection changes. Live checks are periodic, not per-frame guaranteed real-time inference.

The system is intended for local research annotation with appropriate permissions, not surveillance, access control, identity discovery or verification of real-world names. Manually review the grouping, mark uncertainty and document annotation limitations in the research report. Neural inference and accuracy on the original INCLUDE videos have not been independently verified in this release.

### Quiet workspace and popup-loop protection (V5.7)

![Fixed warning strip reporting repeated synthetic callback errors while the main workspace remains open](assets/notification.png)

*Actual GUI after 25 injected identical callback errors. One inline notice reports the repeat count and the application remains accessible. This screenshot shows a synthetic regression test, not an error observed in participant videos.*

Automatic scan results, unavailable-model notices and low-score results remain in the live review panel. Unexpected GUI callback exceptions update the fixed status strip rather than open a new modal error dialog. The first occurrence logs a traceback; consecutive identical errors log additional counts at powers of two. Playback and automatic scanning pause after a callback failure, and **Dismiss** clears the banner. After resolving the reported cause, use **Scan now** or enable Auto scan again. The banner does not correct the underlying error by itself.

Keyboard action handling rejects repeated presses in a short key-repeat sequence, and the save action has a re-entry guard. Saving with no selected signer shows an inline notice instead of a dialog. Intentional confirmation dialogs remain for actions such as a questionable assignment, merge, delete, shortcut conflict and reload. The new behavior does not auto-approve warnings or make automatic identity decisions.

```mermaid
flowchart TD
    A[Background or UI callback] --> B{Error?}
    B -->|No| C[Update existing panel]
    B -->|Yes| D[Log first error and count repeats]
    D --> E[Pause playback and auto scan]
    E --> F[Update one dismissible banner]
    F --> G[Review studio.log and correct cause]
    G --> H[Explicit retry]
```

## 9. Persistence, backup and reload

```mermaid
flowchart TD
    A[Save source changes] --> B[Press Ctrl+R]
    B --> C{Syntax valid?}
    C -->|No| D[Block reload]
    C -->|Yes| E[User confirms reload]
    E --> F[SQLite backup and integrity checks]
    F --> G{Backup verified?}
    G -->|No| D
    G -->|Yes| H[Close current connection]
    H --> I[Launch replacement process]
    I --> J[Restore video, selection and UI state]
```


The default existing-project workspace is `annotations_v4/signer_annotations.db`. The V5.7 patch does not replace or migrate the database. A standalone run can use a separate explicit `--db` path; do not run two app instances against the same database.

| Table | Purpose |
|---|---|
| `videos` | Relative path, category, label, class folder, status, assigned ID, timestamp |
| `signers` | Permanent anonymous IDs |
| `signer_thumbnails` | Local JPEG reference, source video and timestamp |
| `history` | Old/new status and ID for ordinary annotation operations |
| `meta` | Dataset name, current video, view preference, undo boundary and keyboard bindings |
| `retired_signers` | IDs retired by merge/delete and optional retained destination |
| `signer_operations` | Management operations and affected-video counts |

SQLite runs in WAL mode with foreign keys and full synchronous commits. New signer registration commits the ID, crop and assignment together. Confirmed changes persist without exporting CSV. The database and its backups contain sensitive face crops; keep them private.

```text
annotations_v4/
  signer_annotations.db
  studio.log
  backups/
    studio_*.db
    pre_reload/
      reload_*.db
```

The ordinary backup rotation keeps the newest 15 `studio_*.db` snapshots; verified pre-reload backups are kept separately without automatic pruning. Monitor disk usage and maintain a separate private backup. Ctrl+R validates the source syntax, requests confirmation, saves and checks a database snapshot with SQLite `quick_check` and row counts, then closes the old connection and starts a replacement process. A failed verified backup blocks the reload. The app tries to restore video, playback position, selection, filters, speed, view and scroll state. Unsaved selections are not confirmed assignments. Syntax checks cannot guarantee that arbitrary source changes will execute successfully.

This is a **safe relaunch**, not in-process hot swapping. Save source edits in VS Code, wait for the source-change indicator, then press Ctrl+R in the application. Do not manually copy a live WAL-mode database file by itself; use the application's backup API. To restore a snapshot, close the app, preserve the current workspace, and open the snapshot copied to a new path with `--db`. Verify it before replacing any primary workspace.

## 10. CSV output and research integration

The export uses UTF-8 with BOM and includes all videos and their status. IDs and paths below are fictitious examples.

```csv
video_id,video_path,category,label,class_folder,signer_id,status,updated_utc
V000001,Animals/1. Dog/clip_01.MOV,Animals,Dog,1. Dog,S001,assigned,2026-12-25 00:00:00
V000002,Animals/1. Dog/clip_02.MOV,Animals,Dog,1. Dog,,uncertain,2026-12-25 00:00:00
```

The source media remains at its original location. A CSV is an annotation export, not a complete backup: it omits face crops, shortcut settings and history. Use SQLite backups to preserve those records.

For the original BiGRU project, join verified assigned rows to the training manifest using normalized paths, audit the number of distinct signers per class and duplicate video content, exclude uncertain rows from signer-disjoint evaluation or resolve them first, and create group-based partitions with no signer overlap. Keep preprocessing statistics training-only and test data isolated from model tuning. Evaluate accuracy, macro-F1 and inference latency, and separately measure controlled environmental perturbations. Report class coverage, unknown IDs, annotation method and limitations. The annotation tool itself does not implement these experiments.

## 11. Existing project upgrade (V5.6 to V5.7)

Use the separate `upgrade_signer_studio_v5_7.py` patch if you already have V5.6 integrated in the recognition project. The standalone archive contains the full V5.7 source. The patch checks V5.6 source anchors, compiles the result, saves a timestamped source backup and atomically replaces the source only. Repeated installation is a no-op. It does not open or alter the database.

```powershell
$downloads = Join-Path $HOME 'Downloads'
.\.venv-signer\Scripts\python.exe "$downloads\upgrade_signer_studio_v5_7.py"
```

Press Ctrl+R inside the running application and confirm. If a previous version's repeating popup prevents access to Reload, close that version normally if possible and launch the patched file with the dedicated Python environment. If the source is at another location, supply `--file` with its exact path. Never delete the existing SQLite workspace or open two app processes on it at the same time.

## 12. Testing and known limitations

Run the included automated tests from the repository root:

```powershell
.\.venv-signer\Scripts\python.exe -m unittest discover -s tests -v
```

V5.6 verification performed during packaging: all eight database/shortcut tests passed; the patch compiled and repeated installation was a no-op; the consolidated GUI started with a synthetic video in a Linux graphical test environment; the actual shortcut dialog changed a binding, the new key selected the signer, and no pending assignment was changed merely by selection. The tests cover persistence, legacy shortcut initialization, conflict and clear, reserved keys, >9 signers, merge/delete, backup contents and unchanged CSV fields. They do not establish face detection accuracy or guarantee all Windows media playback.

V5.7 verification: eight existing database/shortcut tests passed. A separate instrumented GUI regression test used nine generated video fixtures and six illustrative reference crops, injected 25 consecutive identical callback errors, verified the single banner and disabled auto scan, checked banner dismissal, repeated Enter suppression and release, no-selection notice, and cancelled an explicit unverified assignment without changing its pending status. The registration, comparison, shortcut and merge dialogs were opened and captured. The patch compiled, installed and was idempotent. This does not reproduce the original user's exact popup error, which was not supplied; if a problem persists, inspect `studio.log`.

Still to validate locally: Windows rendering/keyboard focus and codec compatibility with the original files; optional neural model downloads and inference; real-data reference accuracy; complete process relaunch on the target Windows system. The scanner supports the known INCLUDE folder structure; generic datasets may need a custom parser. No biometric matching accuracy or zero-error guarantee is claimed.

## 13. Repository publication and data protection

Suggested repository name: `isl-signer-studio`. Suggested description: *Offline desktop signer annotation and dataset auditing tool for signer-independent Indian Sign Language research.*

Publish source, documentation, synthetic tests and the six synthetic-demo screenshots only. Do not replace these screenshots with real participant images without appropriate permission. The `.gitignore` explicitly allows the bundled documentation screenshots. The included `.gitignore` excludes common local data files, CSV inventories, video files, face images, model weights, logs, databases and virtual environments. Inspect `git status` before committing; `.gitignore` does not protect files already tracked by Git or data stored under unanticipated names. Do not publish participant photographs, crops, identifiable metadata, absolute path inventories, backup databases or dataset videos without permission. Review the dataset license and model licenses. Anonymous IDs are pseudonymous group labels, not proof of anonymization.

A repository license has intentionally not been selected on your behalf. Before public release, choose a license you are authorized to apply to the source and retain appropriate upstream license and attribution notices. Until then, consider keeping the repository private.

## 14. References and acknowledgements

- Original recognition project: https://github.com/shadow-leaked/indian-sign-language-recognition-bigru
- INCLUDE dataset documentation: https://huggingface.co/datasets/ai4bharat/INCLUDE
- OpenCV Zoo: https://github.com/opencv/opencv_zoo
- Python Tkinter: https://docs.python.org/3/library/tkinter.html
- Python SQLite API: https://docs.python.org/3/library/sqlite3.html

This software is a research data-preparation utility. It should be cited separately from the recognition model and the dataset. Add author, institution, release date and citation metadata after verifying the details for your own repository.
