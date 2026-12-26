# ISL research documentation package

Open [docs/research/PROJECT_PROGRESS.md](docs/research/PROJECT_PROGRESS.md) first. The five linked Markdown documents include methodology, results, software details and the roadmap. The `assets/` directory contains nine data-derived charts and six synthetic-demo GUI screenshots. Mermaid diagrams render on GitHub; the PNG charts also work offline in VS Code Markdown preview.

## Install in your existing project (Windows PowerShell)

From the original project root, after downloading the ZIP to Downloads:

```powershell
Expand-Archive -Path "$HOME\Downloads\isl_project_documentation.zip" -DestinationPath . -Force
code .\docs\research\PROJECT_PROGRESS.md
```

Press Ctrl+Shift+V for the Markdown preview. This archive does not overwrite the original README, source code, checkpoints or datasets. It updates `docs/research/` and adds this `START_HERE.md`; back up any existing files of the same names first. Relative image paths require extracting the complete ZIP.

The documentation is a snapshot as of 26 December 2026. The robust candidate is selected from validation results only; improved test and real-time results remain pending.
