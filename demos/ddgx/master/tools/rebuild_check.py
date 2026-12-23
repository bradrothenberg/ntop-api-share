"""Open a finished notebook without the window and rebuild it: python tools/rebuild_check.py <stem>

Runs `ntopcl -v 2` on a copy of native/notebook/<stem>.ntop and writes native/pilot/<stem>_rebuild.json:
exit code, last log line, number of error lines, seconds, nTop version (from the log, or from the
environment variable NTOP_VERSION when the log does not name it).
"""
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))


def main(stem):
    import ntop_env
    scratch = ROOT / '.local' / 'rebuild'
    scratch.mkdir(parents=True, exist_ok=True)
    copy = scratch / f'{stem}.ntop'
    shutil.copyfile(ROOT / 'native' / 'notebook' / f'{stem}.ntop', copy)
    code, seconds = ntop_env.run(['-v', '2', copy], f'rebuild_{stem}.log', f'rebuild {stem}')
    log = (ntop_env.LOGS / f'rebuild_{stem}.log').read_text(errors='replace')
    lines = [l for l in log.splitlines() if l.strip()]
    last = next((l for l in reversed(lines) if 'built' in l.lower()), lines[-1] if lines else '')
    version = re.search(r'nTop(?:ology)?\s+(?:version\s+)?(\d+\.\d+\.\d+)', log)
    res = dict(notebook=f'{stem}.ntop', exit=code, seconds=seconds, last_line=re.sub(r'^[\d:]+\s*\[\w\]:\s*', '', last).strip(),
               errors=sum(1 for l in lines if '[E]' in l), warnings=sum(1 for l in lines if '[W]' in l), blocks_completed=sum(1 for l in lines if l.rstrip().endswith('ms') and ' complete ' in l),
               ntop=version.group(1) if version else os.environ.get('NTOP_VERSION'), when=time.strftime('%Y-%m-%d %H:%M'))
    out = ROOT / 'native' / 'pilot'
    out.mkdir(parents=True, exist_ok=True)
    (out / f'{stem}_rebuild.json').write_text(json.dumps(res, indent=1))
    copy.unlink(missing_ok=True)
    print(json.dumps(res))


if __name__ == '__main__':
    main(sys.argv[1])
