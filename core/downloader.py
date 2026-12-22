import subprocess
import re
import threading
from pathlib import Path
from .paths import aria2_bin


class Download:
    def __init__(self, url: str, out_dir: Path, on_progress, on_done, on_error):
        self.url = url
        self.out_dir = out_dir
        self.on_progress = on_progress
        self.on_done = on_done
        self.on_error = on_error
        self.proc = None
        self._stop = False

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        args = [
            str(aria2_bin()),
            "--console-log-level=warn",
            "--summary-interval=1",
            "--seed-time=0",
            "--dir", str(self.out_dir),
            "--max-connection-per-server=8",
            "--split=8",
            "--min-split-size=1M",
            self.url,
        ]
        try:
            self.proc = subprocess.Popen(
                args,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            for line in self.proc.stdout:
                if self._stop:
                    self.proc.terminate()
                    break
                m = re.search(r"\((\d+)%\)", line)
                if m:
                    self.on_progress(int(m.group(1)))
            rc = self.proc.wait()
            if rc == 0:
                self.on_done()
            else:
                self.on_error(f"aria2 exited {rc}")
        except Exception as e:
            self.on_error(str(e))

    def cancel(self):
        self._stop = True
        if self.proc:
            self.proc.terminate()
