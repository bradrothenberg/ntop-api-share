# nTop Notebook API and native geometry

Read this before live API work. These observations were tested in Notebook API Build 0910, nTop 6.1.0-rc / 42926; inspect the live API before applying them to another build.

## Session and file handling

Verify `sys.executable` inside the API process. File associations and window titles alone do not prove the correct build is serving requests. Inspect the current notebook/custom-block editor before `new_notebook` or `open_notebook`: those operations discard unsaved work without prompting. Save a checkpoint first.

Use one TCP client at a time. The local prototype listens at 127.0.0.1:2323; read through the `py> ` prompt. A timeout does not cancel the command. Reconcile completion markers and state before queuing another mutation. Longer builds benefit from a final file marker so an interrupted client can distinguish completion from failure.

When the user asks to close the session, identify the API PID and executable, save the current notebook/checkpoint, then close that specific process and verify it exited. Do not close unrelated nTop instances by process name. Do not reopen nTop just to document a completed task.

## Fragile recipe/API details

| Detail | Tested behavior |
|---|---|
| Exact functions | Query `list_available_blocks`; versioned identifiers must resolve in the live build. Read method docstrings and block inputs/properties. |
| Geometry units | Recipe numeric lengths are SI metres and angles radians. Pass explicit `m`, `mm`, or `deg` on API writes. Reads use notebook display units, which may be inches. |
| Scalar literals | Only real, point, vector, bool, integer and text have supported set/get operations in this build. Use a small inspected recipe for lists, enums and file paths. |
| Recipe schemas | Integer: `{"type":"integer","value":{"val":0}}`; text: `{"type":"text","value":{"string":"..."}}`; file path: `{"type":"file_path","value":{"val":"..."}}`; metre enum: `{"type":"unit_length_enum","value":{"id":"m"}}`. Verify against a live tiny export on a new build. |
| Reused outputs | Wrap a computed node in a named variable before connecting it to multiple consumers. Plain-block fan-out has silently lost connections. |
| Names and properties | Renaming changes API IDs. Property access does not generally traverse a wrapper to the wrapped block's inputs; wire it before wrapping. Do not assume nested node IDs survive absorption. |
| Custom definitions | `imports` alone is insufficient: `cbRefs` indexes the required entries in `imports`, including transitive dependency indices. A reusable notebook also needs explicit inputs and an output reference; verify these after roundtrip. |
| Custom versions | `open_custom_block(displayname)` may select an older same-named definition. Identify the exact version and edit a distinct new block when appropriate. |
| Computed values | A wrapped scalar result can be read through the variable's `Input`. A reported e_OK alone does not prove meaningful numeric values or a correct solid. |

Do not inject a full aircraft dependency graph as a routine edit. The original graph caused an unstable import; the final self-contained BEA package imports only its kernel and body wrapper. Prefer small capability probes and dependency closures when a new import mechanism is necessary.

## Batch numerical evaluation

Use Import Points -> Evaluate Field -> Point Map -> Export Point Map. Editable Text variables can feed file-path inputs that this build cannot set directly. Use unique query/result paths and validate coordinate correspondence, counts, units, and finite values.

An export can rewrite its previous destination when upstream inputs change. Preserve immutable `.snapshot.csv` or NPZ results before the next mutation; a live export path is not historical evidence. Distinguish XYZ input CSVs from four-column point-map exports.

Keep the actual geometry parametric in native nTop operations. Python may derive fixed reference coefficients and optimize parameter proposals, but user edits should not require rerunning Python to regenerate points.

## Smooth and efficient field construction

The tested BEA block uses a C2 piecewise cubic LE, straight TE, broad edge-offset weights, smooth camber/section-slope/thickness distributions, and a closed class-shape section. The class term `sqrt(f)*(1-f)` closes LE/TE; finite span caps the tip. User-facing body output is separate from the analysis kernel's surface fields.

Avoid expanded de Casteljau expression graphs for this compiler: a prototype stalled during field compilation. Compact Horner chains for low-order reference polynomials and piecewise cubic terms brought import/build back to roughly eight seconds. Recheck numerical stability and native edge locations after changing polynomial representation, especially for high-degree power coefficients.

The original airfoil block reran an external DAT-to-CSV command during rebuild. The final model embeds a smooth approximation to its coordinate data. Keep such one-time data preparation outside a reusable wing's runtime graph.

Native solid tests matter. In the original model, separate LE/TE fields did not bound the entire clipped solid, and near-LE lower/camber fields did not support naive two-Z height extrapolation. A replacement must validate enclosed sections and actual body boundaries, not just copy those diagnostic fields.

## Compatibility checks

On another build, first create/export/reopen a tiny known-unit point/scalar example. Check required signatures and actual input/output contracts, then evaluate a small set of wing boundaries, sections and control perturbations. Retain the tested build and validation status with the result. Prefer the CSV interchange fallback when the notebook recipe/API changes, without claiming that CSV alone migrates the native geometry.
