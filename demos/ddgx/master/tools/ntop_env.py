"""Machine settings and the one way these tools start nTop's command-line program.

MACHINE SETTING (the only machine path in the tools): where ntopcl.exe is installed. Set the environment
variable NTOPCL if nTop is somewhere else:

    set NTOPCL=<full path of ntopcl.exe>

Only one ntopcl job runs at a time: run() takes the lock file .local/locks/ntopcl.lock (it holds who has it and
since when), waits while another job holds it, keeps it fresh while its own job runs and removes it afterwards.
A lock that has not been refreshed for 40 minutes is taken over.
"""
import os
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NTOPCL = os.environ.get('NTOPCL', r'C:\Program Files\nTopology\nTopology\ntopcl.exe')      # <- machine setting
WHO = os.environ.get('NTOP_JOB_OWNER', 'notebook tools')                                   # name written into the lock
LOCK = Path(os.environ['NTOP_LOCK']) if os.environ.get('NTOP_LOCK') else ROOT / '.local' / 'locks' / 'ntopcl.lock'   # NTOP_LOCK: one lock shared by several projects
LOGS = ROOT / '.local' / 'logs'
TMP = ROOT / '.local' / 'tmp'
STALE_S = 40 * 60


def _take(what):
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    told = 0.0
    while True:
        try:
            with open(LOCK, 'x') as f:
                f.write(f'{WHO} | {what} | pid {os.getpid()} | {time.strftime("%Y-%m-%d %H:%M:%S")}\n')
            return
        except FileExistsError:
            try:
                age = time.time() - LOCK.stat().st_mtime
                holder = LOCK.read_text(errors='replace').strip()
            except OSError:
                continue
            if age > STALE_S:
                print(f'ntopcl lock is {age / 60:.0f} min old ({holder}); taking it over', flush=True)
                LOCK.unlink(missing_ok=True)
                continue
            if time.time() - told > 300:
                print(f'waiting for the ntopcl lock: {holder}', flush=True)
                told = time.time()
            time.sleep(10)


def run(arguments, log_name, what='ntopcl job'):
    """Run ntopcl with the given arguments under the lock. Output goes to .local/logs/<log_name>.
    Returns (exit code, seconds)."""
    LOGS.mkdir(parents=True, exist_ok=True)
    TMP.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, TEMP=str(TMP), TMP=str(TMP))
    _take(what)
    t = time.time()
    try:
        with (LOGS / log_name).open('w') as log:
            proc = subprocess.Popen([NTOPCL] + [str(a) for a in arguments], env=env, stdout=log, stderr=subprocess.STDOUT)
            while proc.poll() is None:
                time.sleep(5)
                try:
                    os.utime(LOCK)                                # keep the lock fresh while the job runs
                except OSError:
                    pass
            code = proc.returncode
    finally:
        LOCK.unlink(missing_ok=True)
    return code, round(time.time() - t)


def convert(recipe, notebook, log_name, what=None):
    """`ntopcl convert recipe.json notebook.ntop`: nTop builds the notebook from the recipe and runs it."""
    return run(['convert', recipe, notebook], log_name, what or f'convert {Path(recipe).name}')
