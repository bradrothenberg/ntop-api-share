"""Write docs/inputs.md: every input of the notebook with its section, default value and what it does.

  python tools/inputs_doc.py <stem> [file name in docs/, default inputs.md]

Reads native/notebook/<stem>_layout.json, which tools/build_native.py writes.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(stem, name='inputs.md'):
    layout = json.loads((ROOT / 'native' / 'notebook' / f'{stem}_layout.json').read_text())
    lines = [f'# Inputs of {layout["title"]}', '',
             'Every input is a variable in one of the first sections of the notebook. Change the value in nTop and the',
             'bodies built from formulas follow. Units are in the names. The defaults below are the values the published',
             'notebook was built with.', '']
    section = None
    for row in layout['inputs']:
        if row['section'] != section:
            section = row['section']
            lines += ['', f'## {section}', '', '| Input | Default | What it does |', '|---|---|---|']
        lines.append(f'| {row["name"]} | {row["value"]:g} | {row.get("doc", "")} |')
    out = ROOT / 'docs' / name
    out.parent.mkdir(exist_ok=True)
    out.write_text('\n'.join(lines) + '\n', encoding='utf8')
    print(out, len(layout['inputs']), 'inputs')


if __name__ == '__main__':
    main(*sys.argv[1:3])
