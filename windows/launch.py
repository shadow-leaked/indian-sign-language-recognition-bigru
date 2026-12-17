"""Launch the unchanged application with local timestamped diagnostics."""
import os
import subprocess
import sys
from datetime import datetime
from common import ROOT, PYTHON, log_path, check_model

def main():
    log = log_path("ISL_RUNTIME")
    try:
        with log.open("w", encoding="utf-8") as handle:
            handle.write("ISL Recognition " + str(__import__("runpy").run_path(str(ROOT / "app/metadata.py"))["APP_VERSION"]) + " | Aribam Aditya Sharma\n")
            handle.write("Started: " + datetime.now().isoformat() + "\n")
            handle.flush()
            try:
                check_model()
                if not PYTHON.is_file():
                    raise RuntimeError("Release environment missing. Run Install.cmd first.")
                args = [str(PYTHON), "-X", "faulthandler", "-u", "-m", "app.main"]
                if "--smoke-test" in sys.argv:
                    args.append("--smoke-test")
                env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
                code = subprocess.call(args, cwd=ROOT, env=env, stdout=handle,
                      stderr=subprocess.STDOUT,
                      creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
            except Exception:
                import traceback
                traceback.print_exc(file=handle)
                code = 1
            handle.write("\nExit code: " + str(code) + "\nFinished: " + datetime.now().isoformat() + "\n")
        if code:
            message = "ISL Recognition failed to start or exited with an error. See local log:\n" + str(log)
            if sys.stdout is not None:
                print(message)
            elif os.name == "nt":
                import ctypes
                ctypes.windll.user32.MessageBoxW(None, message, "ISL Recognition", 0x10)
        elif sys.stdout is not None:
            print("Runtime log:", log)
        return code
    except Exception as exc:
        if sys.stdout is not None:
            print(exc)
        elif os.name == "nt":
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, str(exc), "ISL Recognition", 0x10)
        return 1

if __name__ == "__main__":
    sys.exit(main())
