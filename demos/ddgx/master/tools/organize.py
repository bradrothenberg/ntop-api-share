"""Make a converted notebook readable: sections with descriptions, collapsed blocks, body colours, camera.

  python tools/organize.py <stem>

Reads native/notebook/converted/<stem>.ntop (the raw `ntopcl convert` output) and <stem>_layout.json (written with
the recipe by build_native.py: the section of every variable, the order and descriptions of the sections, body
colours, which bodies are shown, the camera) and writes native/notebook/<stem>.ntop.
Only display records and the order of the variables change; the computation is compared before and after.
The result is recorded in <stem>_presentation.json.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import ntop_display as D

FOLDER = ROOT / 'native' / 'notebook'
RAW = FOLDER / 'converted'
PLAIN = (0.65, 0.66, 0.73, 1.0)             # colour of anything that is not a finished body


def organize(stem):
    target, raw = FOLDER / f'{stem}.ntop', RAW / f'{stem}.ntop'
    layout = json.loads((FOLDER / f'{stem}_layout.json').read_text())
    template = json.loads((FOLDER / 'display_template.json').read_text())
    chunks = D.load(raw)
    assert [c.name for c in chunks] == ['turhe', 'main', 'cache'], [c.name for c in chunks]
    fn = D.fn_chunk(chunks)
    code = json.loads(fn.payload)
    before = json.loads(fn.payload)
    byid = {b['id']: b for b in code['code']}
    top = D.top_level(code)
    final = layout['final_bodies']
    sections = layout['sections']
    describe = layout.get('descriptions', {})
    shown = set(layout.get('shown', final))
    missing = [n for n in layout['variables'] if n not in {name for _, name, _ in top}]
    assert not missing, missing[:10]
    key = {i: layout['variables'].get(name, sections[-1]) for i, name, _ in top}
    base = [i for s in sections for i, _, _ in top if key[i] == s]
    # top-down order: a variable used by an earlier one is moved up, just ahead of its first user, into that section
    rank = {s: n for n, s in enumerate(sections)}
    refs = D.references(code)
    order, done = [], set()
    sys.setrecursionlimit(max(10000, sys.getrecursionlimit()))

    def visit(i, sec):
        if i in done:
            return
        done.add(i)
        if rank[sec] < rank[key[i]]:
            key[i] = sec
        for j in sorted(refs.get(i, ())):
            if j in key:
                visit(j, key[i])
        order.append(i)
    for i in base:
        visit(i, key[i])
    assert sorted(order) == sorted(i for i, _, _ in top)
    inputs = {inp['instanceId']: inp for inp in byid[100]['inputs']}
    byid[100]['inputs'] = [inputs[i] for i in order]
    pos = {i: n for n, i in enumerate(order)}
    forward = sorted({byid[i]['name'] for i, r in D.references(code).items() for j in r if pos[j] > pos[i]})
    used = [s for s in sections if any(key[i] == s for i in order)]
    counts = {s: sum(key[i] == s for i in order) for s in used}
    poles, n = [0], 0
    for s in used:
        n += counts[s]
        poles.append(n)
    fn.payload = json.dumps(code, separators=(',', ':')).encode()
    D.set_json(chunks, 'sections', dict(decorations=[dict(collapse=True, description=describe.get(s, ''), name=s) for s in used], poles=poles))
    D.set_json(chunks, 'open', D.open_rows(code, collapsed=True))
    D.set_json(chunks, 'view', [D.view_row(i, byid[i]['type'] == 'implicit', final.get(byid[i]['name'], PLAIN), byid[i]['name'] in final and byid[i]['name'] in shown)
                                for i in order])
    for name in ('customColors', 'res', 'tools'):
        D.set_json(chunks, name, template[name])
    view = layout.get('view') or dict(eye=(10.0, -10.0, 6.0), target=(0.0, 0.0, 0.0), half_height=5.0)
    D.set_json(chunks, 'viewport', D.viewport(template['viewport'], eye=tuple(view['eye']), target=tuple(view['target']), half_height=view['half_height']))
    after = json.loads(fn.payload)
    for data in (before, after):
        root = next(b for b in data['code'] if b['id'] == 100)
        root['inputs'] = sorted(root['inputs'], key=lambda x: x['instanceId'])
    assert before == after, 'display pass changed the computation'
    data = D.dump(chunks)
    out = target
    try:
        target.write_bytes(data)
    except PermissionError:
        out = FOLDER / f'{stem}_organized.ntop'           # the notebook is open in nTop
        out.write_bytes(data)
    check = D.load(out)
    assert D.dump(check) == data and [c.name for c in check] == D.ORDER
    report = dict(notebook=out.name, bytes=len(data), variables=len(order), sections=counts, sections_without_description=[s for s in used if not describe.get(s)],
                  inputs=[i['name'] for i in layout.get('inputs', [])], final_bodies=len(final), bodies_shown=sorted(shown & set(final)),
                  variables_used_before_they_are_defined=forward, all_blocks_collapsed=True, computation_unchanged=True,
                  source_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(), output_sha256=hashlib.sha256(data).hexdigest())
    (FOLDER / f'{stem}_presentation.json').write_text(json.dumps(report, indent=1))
    print(json.dumps(report, indent=1))
    return report


if __name__ == '__main__':
    assert len(sys.argv) > 1, __doc__
    organize(sys.argv[1])
