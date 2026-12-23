"""Fixed bodies: implicit bodies that are stored in the notebook as they are, next to the bodies made by formulas.

A model module lists them in `FIXED`:

    FIXED = dict(folder='fixed', section='41 Fixed detail', bodies=[('rudders.implicit', 'Rudders', 'steel', True), ...])
                                                                    file in the folder, body name, colour key, shown

build_native.py calls the two steps here:
  add(recipe, layout, model)   before `ntopcl convert`: one Import Implicit Body block per file is added to the recipe
  embed(notebook)              after the display pass: each import block is replaced by the body's own data, stored
                               inside the notebook, so the notebook needs no file beside it and names no path
A fixed body does not change with the inputs. To replace one, put a new .implicit file with the same name in the
folder and build again.
"""
import base64
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import ntop_display as D


def add(folder, stem, mod):
    """Append the import blocks to <stem>.json and their names, section, colours to <stem>_layout.json."""
    fixed = mod.FIXED
    recipe_file, layout_file = folder / f'{stem}.json', folder / f'{stem}_layout.json'
    doc, layout = json.loads(recipe_file.read_text()), json.loads(layout_file.read_text())
    section = fixed['section']
    for sec in [section] + [c[4] for c in fixed.get('cut', [])]:
        assert sec in layout['sections'] or sec in [s[0] for s in mod.SECTIONS], f'{sec} is not in SECTIONS'
        if sec not in layout['sections']:
            order = [s[0] for s in mod.SECTIONS]
            layout['sections'] = [s for s in order if s in layout['sections'] or s == sec]
            layout.setdefault('descriptions', {})[sec] = dict(mod.SECTIONS)[sec]
    for n, (file, name, mat, show) in enumerate(fixed['bodies']):
        path = (ROOT / fixed['folder'] / file).resolve()
        assert path.exists(), path
        doc['body'].append({'name': name, 'id': f'fx{n:04d}v', 'type': 'implicit', 'variable': True,
                            'contents': {'func': 'import_implicit<file_path>', 'type': 'implicit', 'id': f'fx{n:04d}i', 'name': 'import_implicit',
                                         'inputs': [{'type': 'file_path', 'value': {'val': str(path)}}]}})
        layout['variables'][name] = section
        layout['final_bodies'][name] = list(mod.COLORS[mat]) + [1.0]
        if show and 'shown' in layout:
            layout['shown'].append(name)
    # bodies built from formulas with fixed bodies cut out of them: FIXED['cut'] = [(new name, formula body, [files], material, section)]
    ids = {Path(file).name: f'fx{n:04d}v' for n, (file, name, mat, show) in enumerate(fixed['bodies'])}
    byname = {v['name']: v for v in doc['body']}
    for n, (name, base, files, mat, section) in enumerate(fixed.get('cut', [])):
        tools = {'func': 'core.list<implicit>', 'type': 'list<implicit>', 'id': f'fc{n:04d}l', 'name': 'core.list',
                 'inputs': [{'ref': {'id': ids[f]}, 'props': []} for f in files]}
        doc['body'].append({'name': name, 'id': f'fc{n:04d}v', 'type': 'implicit', 'variable': True,
                            'contents': {'func': 'boolean_subtract<blend_enum,real_field,implicit,list<implicit>>[5.44.0]', 'type': 'implicit',
                                         'id': f'fc{n:04d}b', 'name': 'boolean_subtract',
                                         'inputs': [{'type': 'blend_enum', 'value': {'enum': 0}},
                                                    {'type': 'real', 'value': {'val': 0.0, 'isFinite': True, 'units': {'length': 1}}},
                                                    {'ref': {'id': byname[base]['id']}, 'props': []}, tools]}})
        layout['variables'][name] = section
        layout['final_bodies'][name] = list(mod.COLORS[mat]) + [1.0]
        if 'shown' in layout:
            layout['shown'].append(name)
    recipe_file.write_text(json.dumps(doc))
    layout_file.write_text(json.dumps(layout, indent=1))
    return len(fixed['bodies'])


def embed(notebook, folder):
    """Replace every Import Implicit Body block of the notebook by the data of the file it reads."""
    notebook = Path(notebook)
    chunks = D.load(notebook)
    main = next(c for c in chunks if c.name == 'main')
    fn = main.find('fn', 'json')
    code = json.loads(fn.payload)
    byid = {b['id']: b for b in code['code']}
    leaves = main.find('leaves')
    index = leaves.find('index')
    vals = {int(e['id']): e for e in json.loads(index.payload)}
    done = []
    for b in list(code['code']):
        if not b['func'].startswith('import_implicit<'):
            continue
        ids = [e['instanceId'] for e in b['inputs']]
        file = Path(vals[ids[0]]['value']['val']).name
        data = (Path(folder) / file).read_bytes()
        for i in ids:
            del vals[i]
            del byid[i]
        b.update(func='', inputs=[], autoc=True, name='Embedded geometry ' + str(b['id']))
        vals[b['id']] = dict(id=str(b['id']), type='implicit', value=dict(base64=base64.b64encode(data).decode()), ver=[1, 1, 0])
        done.append(file)
    code['code'] = list(byid.values())
    fn.payload = json.dumps(code, separators=(',', ':')).encode()
    index.payload = json.dumps(list(vals.values()), separators=(',', ':')).encode()
    if not any(c.typ == 'bin' for c in leaves.children):
        import struct
        leaves.prefix = struct.pack('<Q', 8)
    chunks = [c for c in chunks if c.name != 'cache']                 # results computed from the files; nTop computes them again
    D.set_json(chunks, 'open', D.open_rows(code, collapsed=True))
    text = fn.payload.lower()
    for word in (b'file_path', b'import_implicit', b':\\\\', b':/'):
        assert word not in text, f'{word} is still in the notebook'
    notebook.write_bytes(D.dump(chunks))
    return done


def relative(recipe_file, fixed):
    """After the conversion: store the file names of the recipe relative to the project folder, so that the recipe
    kept beside the notebook names no folder of the machine it was built on. build_native.py writes the full
    paths again before every conversion."""
    recipe_file = Path(recipe_file)
    doc = json.loads(recipe_file.read_text())
    for v in doc['body']:
        c = v.get('contents', {})
        if c.get('func', '').startswith('import_implicit<'):
            c['inputs'][0]['value']['val'] = fixed['folder'] + '/' + Path(c['inputs'][0]['value']['val']).name
    recipe_file.write_text(json.dumps(doc))


if __name__ == '__main__':
    print(embed(sys.argv[1], sys.argv[2]))
