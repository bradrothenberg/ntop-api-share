"""Write an nTop notebook from a model module: one recipe with every body, converted by the installed nTop.

  python tools/build_native.py --model <module> [--stem <name>] [--no-convert] [--only "Body" ...] [key=value ...]

<module> is a file in model/ (without .py) that follows tools/INTERFACE.md. key=value overrides an input of the
model's design table for this build. --only keeps the named bodies (and what they need) and drops the rest: a quick
way to find which body makes a build slow or wrong; give such a trial its own --stem. Written to native/notebook/:
  <stem>.json                 the recipe (every block of the notebook)
  <stem>_layout.json          section of every variable, section order and descriptions, body colours, camera
  <stem>_manifest.json        counts, block types used, input names
  <stem>_checks.json          the check points and the values the Python field has there
  converted/<stem>.ntop       `ntopcl convert` of the recipe (skipped with --no-convert)
  <stem>.ntop                 the same notebook with sections, descriptions, collapsed blocks and colours
"""
import importlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'model'))
sys.path.insert(0, str(ROOT / 'tools'))


def load_model(name, overrides=None):
    """Import model/<name>.py and build it. Returns (module, built model, parts)."""
    mod = importlib.import_module(name)
    for need in ('STEM', 'TITLE', 'DESCRIPTION', 'SECTIONS', 'COLORS', 'VIEW', 'build'):
        assert hasattr(mod, need), f'model/{name}.py has no {need} (see tools/INTERFACE.md)'
    overrides = overrides or {}
    if hasattr(mod, 'design'):
        design = mod.design(**overrides)
    else:
        assert not overrides, f'model/{name}.py has no design(**overrides), so inputs cannot be overridden here'
        design = None
    built = mod.build(design)
    import fieldlab
    for old, new in fieldlab.RENAMED:            # two identical formulas are one variable; make sure the surviving name fits both uses
        print(f'note: one formula was named twice: {old!r} is now {new!r}', flush=True)
    fieldlab.RENAMED.clear()
    parts = list(getattr(built, 'parts', built))
    names = [p.name for p in parts]
    assert len(set(names)) == len(names), 'two bodies have the same name'
    for p in parts:
        assert p.mat in mod.COLORS, f'{p.name}: material {p.mat!r} is not in COLORS'
    return mod, built, parts


def section_names(mod):
    names = [s[0] for s in mod.SECTIONS]
    coord = next((s for s in names if 'coordinates' in s.lower()), None)
    checks = next((s for s in names if 'check' in s.lower()), None)
    assert coord and checks, 'SECTIONS needs a section with "Coordinates" and one with "Checks" in its name'
    return names, coord, checks


def write_recipe(mod, built, parts, stem):
    import fieldlab as fl
    names, coord, checks = section_names(mod)
    r = fl.Recipe(mod.TITLE, mod.DESCRIPTION, coord_section=coord, checks_section=checks, section_order=names)
    for key, value in getattr(mod, 'RECIPE', {}).items():            # optional: max_depth, min_shared
        assert key in ('max_depth', 'min_shared'), key
        setattr(r, key, value)
    for p in parts:
        r.part(p.name, p.field, list(mod.COLORS[p.mat]) + [1.0], p.section, p.lo, p.hi)
    by_name = {p.name: p.field for p in parts}
    points, host = {}, {}
    for name, target, pt in getattr(built, 'checks', []):
        field = by_name[target] if isinstance(target, str) else target
        r.check(name, field, pt)
        points[name] = [float(v) for v in pt]
        host['CHECK ' + name] = float(fl.probe(field, [pt])[0])
    folder = ROOT / 'native' / 'notebook'
    man = r.write(folder, stem)
    # everything the display pass needs travels in the layout file, so organize.py does not import the model
    layout_file = folder / f'{stem}_layout.json'
    layout = json.loads(layout_file.read_text())
    unknown = [s for s in layout['sections'] if s not in names]
    assert not unknown, f'sections used by the model but missing from SECTIONS: {unknown}'
    describe = dict(mod.SECTIONS)
    for s in names:                       # every input is listed in the description of its section
        lines = [f"- {i['name']} (default {i['value']:g}): {i['doc']}" for i in layout['inputs'] if i['section'] == s and i['doc']]
        if lines:
            describe[s] = describe[s].rstrip() + '\n' + '\n'.join(lines)
    layout.update(title=mod.TITLE, descriptions=describe, shown=[p.name for p in parts if p.show],
                  view=dict(eye=list(mod.VIEW['eye']), target=list(mod.VIEW['target']), half_height=float(mod.VIEW['half_height'])))
    layout_file.write_text(json.dumps(layout, indent=1))
    values = getattr(getattr(built, 'd', None), 'values', None)             # a design table, when the model has one
    if not isinstance(values, dict):
        values = {i['name']: i['value'] for i in layout['inputs']}
    (folder / f'{stem}_checks.json').write_text(json.dumps(dict(points=points, host_values=host, inputs=values), indent=1))
    return man, host, folder


def main(args):
    assert '--model' in args, __doc__
    name = args[args.index('--model') + 1]
    over = {}
    for a in args:
        k, eq, v = a.partition('=')
        if eq and not a.startswith('--') and k.isidentifier():
            over[k] = float(v)
    t0 = time.time()
    mod, built, parts = load_model(name, over)
    stem = args[args.index('--stem') + 1] if '--stem' in args else mod.STEM
    if '--only' in args:
        i = args.index('--only')
        only = []
        for a in args[i + 1:]:
            if a.startswith('--') or '=' in a:
                break
            only.append(a)
        assert '--stem' in args, 'give a trial build with --only its own --stem'
        parts = [p for p in parts if p.name in only]
        assert len(parts) == len(only), f'bodies: {[p.name for p in mod.build(None).parts]}' if False else 'unknown body name after --only'
        built.checks = [c for c in getattr(built, 'checks', []) if not isinstance(c[1], str) or c[1] in only]
    man, host, folder = write_recipe(mod, built, parts, stem)
    fixed = hasattr(mod, 'FIXED') and '--only' not in args
    if fixed:                                 # bodies stored as they are (tools/fixed_bodies.py)
        import fixed_bodies
        print('fixed bodies added to the recipe:', fixed_bodies.add(folder, stem, mod), flush=True)
    size = (folder / f'{stem}.json').stat().st_size
    print(f'{stem}: {len(parts)} bodies, {man["variables"]} variables, {len(man["controls"])} inputs, {man["graph_nodes"]} graph nodes, '
          f'recipe {size / 1e6:.2f} MB, {time.time() - t0:.0f} s', flush=True)
    print('host checks', {k: round(v, 5) for k, v in host.items()}, flush=True)
    if '--no-convert' in args:
        return
    import ntop_env
    out = folder / 'converted'
    out.mkdir(exist_ok=True)
    part = out / f'{stem}.partial.ntop'
    part.unlink(missing_ok=True)
    code, seconds = ntop_env.convert(folder / f'{stem}.json', part, f'convert_{stem}.log')
    print('ntopcl exit', code, 'seconds', seconds, 'bytes', part.stat().st_size if part.exists() else None, flush=True)
    (folder / f'{stem}_convert.json').write_text(json.dumps(dict(ntopcl_exit=code, seconds=seconds, bytes=part.stat().st_size if part.exists() else None,
                                                                 when=time.strftime('%Y-%m-%d %H:%M')), indent=1))
    if part.exists() and part.stat().st_size > 10000:
        part.replace(out / f'{stem}.ntop')
        import organize
        organize.organize(stem)
        if fixed:
            import hashlib
            done = fixed_bodies.embed(folder / f'{stem}.ntop', ROOT / mod.FIXED['folder'])
            data = (folder / f'{stem}.ntop').read_bytes()
            (folder / f'{stem}_fixed.json').write_text(json.dumps(dict(embedded=done, bytes=len(data), sha256=hashlib.sha256(data).hexdigest()), indent=1))
            print('fixed bodies stored in the notebook:', len(done), 'notebook bytes', len(data), flush=True)
            fixed_bodies.relative(folder / f'{stem}.json', mod.FIXED)
    else:
        print((ntop_env.LOGS / f'convert_{stem}.log').read_text(errors='replace')[-2000:])
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
