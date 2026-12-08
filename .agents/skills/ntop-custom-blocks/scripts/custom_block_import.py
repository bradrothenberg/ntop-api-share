"""nTop custom-block import helper — recipe-carrier packaging + live orchestration.

Verified against Notebook API build 43139 (6.2.0-rc). Two shapes were exercised
live and both survived a save/reopen with correct values:

  - standalone: a source notebook with no custom-block dependencies of its own
    ("Double Length": real input Length -> real output Double Length).
  - dependency-nested: a parent notebook with two calls to "Single Panel Wing Edges" 1.0.5
    and three retained dependency versions (1.0.3, 1.0.4, 1.0.5).

The packaging functions below (`flatten_definition`, `build_import_carrier`,
`validate_carrier`) are pure — no `notebook` object touches them — and are
covered offline by `test_custom_block_import.py` in this same directory. The
orchestration functions (`snapshot_carrier_meta`, `check_preconditions`,
`import_custom_block`) need a live Notebook API console; see
../../ntop-notebook-api/SKILL.md for how to get one, and
../SKILL.md for the end-to-end workflow this script fits into.

Recursion beyond two levels (a dependency that itself embeds a dependency) is
handled by the same flatten/remap logic but was NOT exercised live — treat
that path as a generalization of verified behavior, not itself verified.
"""
import json
import uuid
from pathlib import Path


# --------------------------------------------------------------------------
# Packaging — pure functions, no `notebook` dependency. Safe to unit test.
# --------------------------------------------------------------------------

def _checked_refs(refs, count):
    if not isinstance(refs, list):
        raise ValueError('cbRefs must be a list')
    if any(type(i) is not int or not 0 <= i < count for i in refs):
        raise ValueError(f'cbRefs indices must be integers in [0, {count})')
    return refs


def _remap_refs(defn, index_map):
    result = dict(defn)
    if 'cbRefs' in result:
        result['cbRefs'] = [index_map[i] for i in
                            _checked_refs(result['cbRefs'], len(index_map))]
    return result


def _flatten_scope(entries):
    """Return flattened entries and original-index -> flat-index mapping.

    Entries without their own imports reference siblings in this scope.
    Entries with imports reference that local scope instead. Resolve those
    scopes separately, then shift every local reference when appending it.
    """
    flat, index_map, sibling_refs = [], [], []
    for entry in entries:
        if 'imports' in entry:
            local, local_map = _flatten_scope(entry['imports'])
            own = _remap_refs({k: v for k, v in entry.items() if k != 'imports'}, local_map)
            offset = len(flat)
            # All references in this local group now address its flat list.
            shifted_map = list(range(offset, offset + len(local)))
            flat.extend(_remap_refs(item, shifted_map) for item in local)
            own = _remap_refs(own, shifted_map)
        else:
            own = dict(entry)
            sibling_refs.append(len(flat))
        index_map.append(len(flat))
        flat.append(own)
    # Sibling references can point forward, so resolve after collecting all indices.
    for idx in sibling_refs:
        flat[idx] = _remap_refs(flat[idx], index_map)
    return flat, index_map


def flatten_definition(defn):
    """Flatten the exported import table, preserving versions and reference scope.

    Return (dependencies, source_copy). Do not deduplicate entries: the verified
    wing export retained three distinct versions, not one copy per call site.
    Nested-scope remapping is checked offline, not independently verified live.
    """
    deps, index_map = _flatten_scope(defn.get('imports', []))
    own = _remap_refs({k: v for k, v in defn.items() if k != 'imports'}, index_map)
    return deps, own


def build_import_carrier(source_defn, carrier_meta):
    """Build the carrier recipe that registers `source_defn` as one
    addressable custom-block definition, standalone or dependency-nested.

    `carrier_meta` should be the *consuming* notebook's own
    name/displayname/description/namespaces/version (see
    `snapshot_carrier_meta`) — importing a recipe can overwrite the
    notebook-level name/description with the recipe's, so the carrier must
    carry the consumer's own values forward rather than leave them to
    whatever the source recipe happened to have.

    The standalone case is the dependency-nested case with zero dependencies:
    `flatten_definition` returns `deps=[]`, so `imports` ends up as exactly
    `[flat_source]` with `cbRefs=[0]` — the same shape the standalone-only
    helper produced by hand.
    """
    deps, flat = flatten_definition(source_defn)
    imports = deps + [flat]
    carrier = dict(carrier_meta)
    carrier.update(body=[], inputs=[], imports=imports, cbRefs=[len(imports) - 1])
    return carrier


def _function_key(identifier):
    """Compare exact input signature and version; omitted version means 1.0.0."""
    if '[' in identifier:
        signature, version = identifier.rsplit('[', 1)
        return signature.removesuffix('<>'), version.rstrip(']')
    return identifier.removesuffix('<>'), '1.0.0'


def _definition_key(defn):
    types = ','.join(item['type'] for item in defn.get('inputs', []))
    signature = defn['name'] + (f'<{types}>' if types else '')
    version = '.'.join(map(str, defn.get('version', [1, 0, 0])))
    return signature, version


def _custom_calls(node):
    if isinstance(node, dict):
        func = node.get('func')
        if isinstance(func, str) and func.startswith('user_func_'):
            yield func
        for value in node.values():
            yield from _custom_calls(value)
    elif isinstance(node, list):
        for value in node:
            yield from _custom_calls(value)


def validate_carrier(carrier):
    """Reject nested import tables, invalid indices, and unresolved exact calls.

    This is an offline consistency check, not proof of native import success.
    Preserve actual identifiers and versions; do not infer version substitution.
    """
    imports = carrier.get('imports')
    refs = carrier.get('cbRefs')
    if not isinstance(imports, list) or not imports:
        raise ValueError('carrier has no imports to register')
    if not refs:
        raise ValueError('carrier has no cbRefs naming which import to register')
    _checked_refs(refs, len(imports))
    for idx, defn in enumerate(imports):
        if 'imports' in defn:
            raise ValueError(f'imports[{idx}] still carries nested imports (Corrupt model shape)')
        local_refs = _checked_refs(defn.get('cbRefs', []), len(imports))
        available = {_definition_key(imports[i]) for i in local_refs}
        for call in _custom_calls([defn.get('body', []), defn.get('inputs', [])]):
            if _function_key(call) not in available:
                raise ValueError(
                    f'imports[{idx}] calls {call}, but its cbRefs do not resolve '
                    'that signature and version (Invalid function shape)')
    return True


# --------------------------------------------------------------------------
# Live orchestration — everything below needs `notebook` from a running
# Notebook API console. See ../../ntop-notebook-api/SKILL.md for how to get
# one; this script assumes it's already bound, the same way the console
# itself binds it.
# --------------------------------------------------------------------------

def _read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def _write_json(obj, path):
    Path(path).write_text(json.dumps(obj, indent=2), encoding='utf-8')


def snapshot_carrier_meta(notebook, work_dir):
    """Read the consuming notebook's own name/displayname/description/
    namespaces/version via a throwaway recipe export. The API has no direct
    getter for notebook-level name/description, so this export is purely an
    inspection fallback -- it is not itself an authoring step.
    """
    token = uuid.uuid4().hex
    snapshot_path = Path(work_dir) / f'consumer-before-import-{token}.json'
    notebook.export_as_recipe(str(snapshot_path))
    current = _read_json(snapshot_path)
    return {key: current[key] for key in
            ('name', 'displayname', 'description', 'namespaces', 'version')
            if key in current}


def check_preconditions(notebook, definitions):
    """Refuse to import if the custom-block editor is open, or if any
    definition in `definitions` (the source plus every flattened dependency)
    already has a matching entry in `list_custom_blocks()`.

    The editing-context check and the top-level duplicate-of-the-registered-
    definition check are both exercised by the verified standalone case. The
    dependency-name half of the duplicate check is a conservative addition,
    not itself verified against a real collision -- a dependency embedded
    only inside a parent's carrier entry does not register as its own
    addable block (confirmed: the wing-edges consumer's body only ever
    instantiates "Two Panel Wing Edges", never "Single Panel Wing Edges"
    directly), so this guard only fires if that dependency happened to be
    imported standalone before. Its purpose is to avoid silently creating a
    second, divergent snapshot of a function already present in the
    notebook -- re-importing on top of an existing definition is a
    deliberate interface-change operation (see ../references/interfaces.md),
    not something this helper should do by accident.
    """
    open_cb = notebook.current_open_custom_block()
    if open_cb.get('name'):
        raise RuntimeError('Close the custom-block editor before importing into the main notebook.')

    existing_names = {item['id'].split('<', 1)[0] for item in notebook.list_custom_blocks()}
    for defn in definitions:
        name = defn.get('name')
        if name in existing_names:
            label = defn.get('displayname') or name
            raise RuntimeError(
                f'{label} ({name}) already has a matching entry in list_custom_blocks(). '
                'Refusing to silently duplicate or change its interface -- see the '
                'interface-change workflow in ../references/interfaces.md if this is a '
                'deliberate update.')


def import_custom_block(notebook, source_path, work_dir):
    """Import a source recipe -- standalone or dependency-nested -- as one
    addressable custom-block definition in the currently open consumer
    notebook. Returns the `list_custom_blocks()` entry for the new definition.

    `source_path` is a recipe JSON exported from the source notebook with
    `export_as_recipe()` after that notebook's output was marked with
    `set_block_as_output()`. If the source notebook itself placed another
    custom block, that recipe already carries the nested `imports`/`cbRefs`
    shape `flatten_definition` expects -- no separate extraction step needed.
    """
    source = _read_json(source_path)
    if not source.get('output'):
        raise ValueError('Source needs a designated notebook output (set_block_as_output in the source notebook).')

    deps, flat = flatten_definition(source)
    check_preconditions(notebook, deps + [flat])

    carrier_meta = snapshot_carrier_meta(notebook, work_dir)
    carrier = build_import_carrier(source, carrier_meta)
    validate_carrier(carrier)

    token = uuid.uuid4().hex
    payload_path = Path(work_dir) / f'custom-block-import-{token}.json'
    _write_json(carrier, payload_path)
    notebook.import_recipe(str(payload_path))

    matches = [item for item in notebook.list_custom_blocks()
               if item['id'].split('<', 1)[0] == flat['name']]
    if len(matches) != 1:
        raise RuntimeError(f'Import did not resolve to one custom-block definition: {matches!r}')
    print('Imported:', matches[0])
    return matches[0]


if __name__ == '__main__':
    print(__doc__)
