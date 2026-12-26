"""Run a Python command with live console output and a timestamped UTF-8 log.

From the project root:
    .venv/Scripts/python.exe run_logged.py src/extract_landmarks_95.py --check
    .venv/Scripts/python.exe run_logged.py src/extract_landmarks_95.py --limit 10
    .venv/Scripts/python.exe run_logged.py src/extract_landmarks_95.py
The original script and its output files are not modified by this launcher.
"""
from datetime import datetime
from pathlib import Path
import os
import re
import signal
import subprocess
import sys
import time


def main():
    args = sys.argv[1:]
    if not args or args[0] in {'-h', '--help'}:
        print(__doc__)
        return 0 if args else 2
    root = Path.cwd()
    logs = root / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    name = Path(args[0]).stem if args[0] not in {'-m', '-c'} else ('module' if args[0] == '-m' else 'python_command')
    if '--check' in args:
        name += '_check'
    if '--audit-content' in args:
        name += '_audit_content'
    if '--limit' in args:
        name += '_pilot'
    name = re.sub(r'[^a-zA-Z0-9_.-]', '_', name)[:100] or 'python'
    path = logs / f'{name}_{datetime.now():%Y%m%d_%H%M%S_%f}.log'
    cmd = [sys.executable, '-u', *args]
    env = dict(os.environ, PYTHONUNBUFFERED='1', PYTHONIOENCODING='utf-8')
    start = time.monotonic()
    proc = None
    code = 1
    with path.open('x', encoding='utf-8', buffering=1) as log:
        def emit(message):
            log.write(message)
            log.flush()
            try:
                sys.stdout.write(message)
                sys.stdout.flush()
            except UnicodeEncodeError:
                encoding = sys.stdout.encoding or 'utf-8'
                sys.stdout.write(message.encode(encoding, errors='replace').decode(encoding))
                sys.stdout.flush()
        emit(f'Log: {path}\nStarted: {datetime.now().astimezone().isoformat()}\nWorking directory: {root}\nCommand: {subprocess.list2cmdline(cmd)}\n' + '-' * 70 + '\n')
        try:
            proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', bufsize=1)
            for line in proc.stdout:
                emit(line)
            code = proc.wait()
        except KeyboardInterrupt:
            emit('\n[Logger] Interrupt requested; waiting for child to stop.\n')
            if proc is not None:
                # The foreground console normally delivers Ctrl+C to both processes.
                # On POSIX, also request a graceful stop if the child is still active.
                if os.name != 'nt' and proc.poll() is None:
                    try:
                        proc.send_signal(signal.SIGINT)
                    except ProcessLookupError:
                        pass
                try:
                    remaining, _ = proc.communicate(timeout=15)
                    if remaining:
                        emit(remaining)
                except (subprocess.TimeoutExpired, KeyboardInterrupt):
                    emit('[Logger] Child did not exit in time; terminating it.\n')
                    proc.terminate()
                    try:
                        remaining, _ = proc.communicate(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        remaining, _ = proc.communicate()
                    if remaining:
                        emit(remaining)
            code = 130
        except OSError as exc:
            emit(f'\n[Logger] {type(exc).__name__}: {exc}\n')
            if proc is not None and proc.poll() is None:
                proc.terminate()
                proc.wait()
            code = 1
        finally:
            if proc is not None and proc.stdout is not None:
                proc.stdout.close()
            emit('\n' + '-' * 70 + f'\nFinished: {datetime.now().astimezone().isoformat()}\nElapsed seconds: {time.monotonic()-start:.2f}\nExit code: {code}\nLog saved: {path}\n')
    return code


if __name__ == '__main__':
    sys.exit(main())
