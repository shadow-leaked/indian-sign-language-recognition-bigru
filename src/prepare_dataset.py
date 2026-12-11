from __future__ import annotations
import csv
import os
import shutil
import re
import subprocess
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]

DATASET = Path(
    os.environ.get(
        "ISL_DATASET_ROOT",
        str(PROJECT / "datasets" / "INCLUDE")
    )
).expanduser()

DESTINATION = PROJECT / "datasets" / "INCLUDE_Selected"

SEVEN_ZIP = Path(
    os.environ.get("ISL_7ZIP")
    or shutil.which("7z")
    or shutil.which("7z.exe")
    or str(
        Path(os.environ.get("ProgramFiles", ""))
        / "7-Zip" / "7z.exe"
    )
)
INVENTORY = PROJECT / 'processed' / 'include_class_inventory.csv'
MANIFEST_DIR = PROJECT / 'processed' / 'include_40class'
TARGET_CLASSES = 40
VIDEO_EXTENSIONS = {'.mov', '.mp4', '.avi', '.mkv'}


def list_archive(archive: Path) -> list[dict]:
    command = [str(SEVEN_ZIP), 'l', '-slt', str(archive)]
    proc = subprocess.run(command, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')
    if proc.returncode != 0:
        raise RuntimeError(f'Could not inspect {archive}:\n{proc.stderr}')
    records = []
    for block in re.split(r'\r?\n\s*\r?\n', proc.stdout):
        fields = {}
        for line in block.splitlines():
            if ' = ' in line:
                key, value = line.split(' = ', 1)
                fields[key.strip()] = value.strip()
        member = fields.get('Path', '').replace('\\', '/')
        if fields.get('Folder') != '-' or Path(member).suffix.lower() not in VIDEO_EXTENSIONS:
            continue
        parts = member.split('/')
        if len(parts) < 3 or any(p in ('', '.', '..') for p in parts) or ':' in member:
            raise RuntimeError(f'Unsafe or unexpected member path: {member}')
        records.append({'member': member, 'label': parts[-2],
                        'size_bytes': int(fields.get('Size', 0))})
    return records


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with path.open('w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    for path in (DATASET, PROJECT):
        if not path.is_dir():
            raise FileNotFoundError(f'Folder not found: {path}')
    if not SEVEN_ZIP.is_file():
        raise FileNotFoundError(f'7-Zip not found: {SEVEN_ZIP}')
    if not INVENTORY.is_file():
        raise FileNotFoundError(f'Inventory not found: {INVENTORY}')

    with INVENTORY.open(newline='', encoding='utf-8-sig') as f:
        inventory = list(csv.DictReader(f))
    required = {'archive', 'label', 'videos', 'size_mb'}
    if not inventory or not required.issubset(inventory[0]):
        raise ValueError('Inventory CSV must have archive,label,videos,size_mb columns')
    # Highest counts first, with deterministic tie-breaking.
    selected = sorted(inventory, key=lambda r: (-int(r['videos']), r['archive'], r['label']))[:TARGET_CLASSES]
    if len(selected) < TARGET_CLASSES:
        raise ValueError('Fewer than 40 classes in inventory')
    selected_keys = {(r['archive'], r['label']) for r in selected}
    archives = sorted({r['archive'] for r in selected})
    by_archive = defaultdict(list)
    for archive_name in archives:
        archive = DATASET / archive_name
        if not archive.is_file():
            raise FileNotFoundError(archive)
        for entry in list_archive(archive):
            if (archive_name, entry['label']) in selected_keys:
                by_archive[archive_name].append(entry)

    manifest = []
    for archive_name in archives:
        for entry in by_archive[archive_name]:
            relative = Path(*entry['member'].split('/'))
            manifest.append({
                'archive': archive_name,
                'label': entry['label'],
                'archive_member': entry['member'],
                'video_path': str(DESTINATION / relative),
                'size_bytes': entry['size_bytes'],
            })
    counts = defaultdict(int)
    for row in manifest:
        counts[(row['archive'], row['label'])] += 1
    for row in selected:
        key = (row['archive'], row['label'])
        if counts[key] != int(row['videos']):
            raise RuntimeError(f'Inventory mismatch for {key}: expected {row["videos"]}, found {counts[key]}')
    expected_bytes = sum(row['size_bytes'] for row in manifest)
    print(f'Selected classes: {len(selected)}')
    print(f'Selected videos: {len(manifest)}')
    print(f'Uncompressed size: {expected_bytes / 1024**3:.2f} GiB')
    print('Archives:', ', '.join(archives))
    print('Destination:', DESTINATION)
    print('\nSelected classes:')
    for row in selected:
        print(f'  {row["archive"]:20} {row["label"]:25} {row["videos"]:>2}')

    import shutil
    free_bytes = shutil.disk_usage(DESTINATION.anchor).free
    if free_bytes < expected_bytes + 2 * 1024**3:
        raise RuntimeError('Insufficient free space; require estimated size plus 2 GiB margin')

    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    DESTINATION.mkdir(parents=True, exist_ok=True)
    write_csv(MANIFEST_DIR / 'selected_classes.csv', selected,
              ['archive', 'label', 'videos', 'size_mb'])
    write_csv(MANIFEST_DIR / 'selected_videos.csv', manifest,
              ['archive', 'label', 'archive_member', 'video_path', 'size_bytes'])

    print('\nStarting selective extraction (original archives remain unchanged)...', flush=True)
    for archive_name in archives:
        members = [row['member'] for row in by_archive[archive_name]]
        list_file = MANIFEST_DIR / (archive_name.replace('.rar', '') + '_members.txt')
        list_file.write_text('\n'.join(members) + '\n', encoding='utf-8')
        command = [str(SEVEN_ZIP), 'x', str(DATASET / archive_name),
                   '@' + str(list_file), '-scsUTF-8', '-aos',
                   '-o' + str(DESTINATION), '-y']
        print(f'Extracting {archive_name}: {len(members)} videos', flush=True)
        result = subprocess.run(command)
        if result.returncode != 0:
            raise RuntimeError(f'7-Zip failed on {archive_name} (exit {result.returncode})')

    missing, size_mismatch = [], []
    for row in manifest:
        path = Path(row['video_path'])
        if not path.is_file():
            missing.append(str(path))
        elif path.stat().st_size != row['size_bytes']:
            size_mismatch.append(str(path))
    print(f'\nVerified files present: {len(manifest) - len(missing) - len(size_mismatch)}/{len(manifest)}')
    print(f'Missing files: {len(missing)}; size mismatches: {len(size_mismatch)}')
    if missing or size_mismatch:
        report = MANIFEST_DIR / 'extraction_issues.txt'
        report.write_text('MISSING:\n' + '\n'.join(missing) + '\nSIZE MISMATCH:\n' + '\n'.join(size_mismatch), encoding='utf-8')
        raise RuntimeError(f'Extraction incomplete. Review {report}')
    print(f'Manifest: {MANIFEST_DIR / "selected_videos.csv"}')
    print('SUCCESS. Next: video decoding and landmark extraction audit.')

if __name__ == '__main__':
    main()
