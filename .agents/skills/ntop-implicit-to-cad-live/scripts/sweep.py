"""Batch runner for a parameter sweep: one folder per design, one status per design, no design
stops the others.

    from sweep import run_sweep
    def one(name, changes, out_dir, log):
        # set the inputs, read them back, build, write, run the gates ...
        return rep, checks, ok          # gates record, [(text, passed)], all passed
    results = run_sweep({"nominal": {}, "long": {"Length": 250.0}}, one, "out", restore=lambda: ...)

Status of a design:
    pass       every gate passed
    gate_fail  a file was written but a gate failed (the file is not to be delivered)
    layout     the design does not fit the fixed face layout (LayoutError with the reason, no file)
    error      anything else (the traceback is in the design's log.txt)
Exit code for scripts: 0 if every design passed, 2 otherwise.
"""
import json, os, time, traceback

from brep import LayoutError, FoldError


def run_design(name, changes, one, out_root):
    t0 = time.time()
    out = os.path.join(out_root, name)
    os.makedirs(out, exist_ok=True)
    res = dict(name=name, changes={k: (v if isinstance(v, str) else float(v)) for k, v in changes.items()})
    lines = []

    def log(*a):
        line = " ".join(str(x) for x in a)
        lines.append(line)
        print("  " + line, flush=True)
    try:
        rep, checks, ok = one(name, changes, out, log)
        for t, k in checks:
            log("PASS" if k else "FAIL", t)
        rep["checks"] = [[t, bool(k)] for t, k in checks]
        rep["pass"] = bool(ok)
        json.dump(rep, open(os.path.join(out, "%s.verify.json" % name), "w"), indent=1, default=float)
        res.update(status="pass" if ok else "gate_fail", failed=[t for t, k in checks if not k])
        for key, src in (("faces", ("strict_read", "faces")), ("tol", ("strict_read", "max_tolerance_mm")), ("cad_p99", ("cad_to_model", "p99_mm")),
                         ("cad_worst", ("cad_to_model", "worst_mm")), ("model_worst", ("model_to_cad", "worst_mm"))):
            res[key] = rep[src[0]][src[1]]
    except (LayoutError, FoldError) as e:
        res.update(status="layout", error=str(e))
        log("LAYOUT:", e)
    except Exception as e:                                          # noqa: BLE001
        res.update(status="error", error="%s: %s" % (type(e).__name__, e))
        log("ERROR:", traceback.format_exc())
    res["seconds"] = round(time.time() - t0, 1)
    open(os.path.join(out, "log.txt"), "w", encoding="utf-8").write("\n".join(lines))
    return res


def run_sweep(designs, one, out_root, restore=None):
    """designs: {name: {input: value}}. one(name, changes, out_dir, log) -> (rep, checks, ok).
    restore() is called at the end, whatever happened (put the notebook back as it was).
    Results are written to out_root/sweep_results.json after every design."""
    os.makedirs(out_root, exist_ok=True)
    rf = os.path.join(out_root, "sweep_results.json")
    old = json.load(open(rf)) if os.path.exists(rf) else []
    results = []
    try:
        for n, changes in designs.items():
            print("=== %s  %s" % (n, changes), flush=True)
            results.append(run_design(n, changes, one, out_root))
            done = {r["name"] for r in results}
            json.dump([r for r in old if r["name"] not in done] + results, open(rf, "w"), indent=1, default=float)
    finally:
        if restore:
            restore()
    print("\n%-24s %-10s %6s %9s %9s %9s %9s %7s" % ("design", "status", "faces", "tol", "cad p99", "cad worst", "mdl worst", "time"))
    for r in results:
        g = lambda k, f: (f % r[k]) if k in r else "-"
        print("%-24s %-10s %6s %9s %9s %9s %9s %6.0fs" % (r["name"], r["status"], r.get("faces", "-"), g("tol", "%.1e"), g("cad_p99", "%.4f"),
                                                         g("cad_worst", "%.4f"), g("model_worst", "%.4f"), r["seconds"]))
    return results


def exit_code(results):
    return 0 if all(r["status"] == "pass" for r in results) else 2
