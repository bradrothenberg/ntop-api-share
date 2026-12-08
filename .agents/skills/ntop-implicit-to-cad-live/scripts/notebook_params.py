"""Set the inputs of the open nTop notebook, wait for the rebuild, and read every number back.

The build must not carry a second copy of the design's numbers. Set the inputs through the
Notebook API, then export the notebook as a recipe and read from that file what the build needs:
the inputs you set and the constants inside custom blocks. Recipe lengths are SI (metres, radians).

    set_inputs(console, [("Block id", "Input name", 12.5, "mm"), ("Other block", "Count", 4, None)])
    wait_built(console, "Blended Union")
    r = export_recipe(console, "work/design/recipe.json")
    length = variable(r["body"], "Length") * 1000.0                       # a named variable, in mm
    blk = instances(r["body"], import_by_displayname(r, "My custom block")["name"])[0]
"""
import json, os


def set_inputs(console, items, timeout=600):
    """items: (block id, input name, value, unit or None). Strings and plain numbers go without a
    unit. One console line per input; follow with wait_built on the body the build reads."""
    for block, name, value, unit in items:
        if unit:
            console.run("notebook.set_block_input(%r, %r, %r, %r)" % (block, name, float(value), unit), timeout)
        else:
            console.run("notebook.set_block_input(%r, %r, %r)" % (block, name, value if isinstance(value, str) else float(value)), timeout)


def wait_built(console, block, timeout=900):
    """Ask for the build state of a block (the call blocks until nTop has finished) and require e_OK."""
    st = console.ask("notebook.block_state(%r)" % block, timeout)
    if st.get("buildState") != "e_OK":
        raise RuntimeError("nTop did not rebuild %s: %r" % (block, st))
    return st


def export_recipe(console, path, timeout=300):
    """Export the open notebook as a recipe JSON (overwrites path) and return it as a dict."""
    path = os.path.abspath(path).replace("\\", "/")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    console.run("notebook.export_as_recipe(r'%s')" % path, timeout)
    return json.load(open(path, encoding="utf-8"))


def node_value(node):
    """Number (SI), string or enum index held by a recipe input node; None if it is wired."""
    v = node.get("value")
    if isinstance(v, dict):
        for k in ("val", "string", "enum"):
            if k in v:
                return v[k]
    return None


def find_nodes(tree, pred, out=None):
    """Every dict in a recipe tree for which pred(node) is true."""
    out = [] if out is None else out
    if isinstance(tree, dict):
        if pred(tree):
            out.append(tree)
        for v in tree.values():
            find_nodes(v, pred, out)
    elif isinstance(tree, list):
        for v in tree:
            find_nodes(v, pred, out)
    return out


def variable(body, name):
    """Value of the named variable `name` in a recipe body (the notebook's, or a custom block's)."""
    hit = [b for b in body if b.get("name") == name]
    if len(hit) != 1:
        raise KeyError("variable %r found %d times in the recipe" % (name, len(hit)))
    return node_value(hit[0]["contents"])


def import_by_displayname(recipe, displayname):
    """The definition of a custom block used by the notebook: its inputs (names, in order) and body."""
    hit = [i for i in recipe.get("imports", []) if i.get("displayname") == displayname]
    if len(hit) != 1:
        raise KeyError("custom block %r found %d times among the recipe's imports" % (displayname, len(hit)))
    return hit[0]


def instances(tree, func_prefix):
    """Block instances whose function identifier starts with func_prefix (a custom block's name
    from import_by_displayname, or e.g. 'boolean_union<')."""
    return find_nodes(tree, lambda n: isinstance(n.get("func"), str) and n["func"].startswith(func_prefix))


def input_value(instance, definition, input_name, wired_from=None):
    """Value of one input of a custom-block instance, by the input's name in the definition. A
    wired input holds no value: pass the recipe body as wired_from to follow the reference to a
    named variable."""
    names = [i["name"] for i in definition["inputs"]]
    node = instance["inputs"][names.index(input_name)]
    v = node_value(node)
    if v is None and wired_from is not None and "ref" in node:
        tgt = [b for b in wired_from if b.get("id") == node["ref"]["id"]]
        if tgt:
            v = node_value(tgt[0]["contents"])
    return v
