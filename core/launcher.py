import subprocess
from pathlib import Path


def launch(exe_path: str, cwd: str):
    Path(cwd).mkdir(parents=True, exist_ok=True)
    flags = 0
    if hasattr(subprocess, "DETACHED_PROCESS"):
        flags = subprocess.DETACHED_PROCESS
    subprocess.Popen(
        [exe_path],
        cwd=cwd,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=flags,
    )
