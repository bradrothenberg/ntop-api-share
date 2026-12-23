# DDG(X) concept: current master

The current DDG(X) exterior notebook, saved on 21 December 2026 and added here on 23 December 2026.
Nothing here is Navy data. The arrangement follows the public 2022 concept picture, and every dimension is an assumption of the model.

![Side view](docs/img/side.png)

## Open it

Open [ddgx-concept-exterior.ntop](ddgx-concept-exterior.ntop) in nTop 6.6 or later. Save a working copy before editing.

- The hull, deckhouses, stacks and mast are editable field formulas with 39 inputs in five input sections. Read [the input table](docs/inputs.md).
- Twelve detail bodies are embedded as fixed implicit bodies: sonar dome, bilge keels, skeg, shaft lines, propellers, rudders, gun, launchers, radar arrays, mast sensors, weapons and directors, anchors and boats. They do not follow the inputs. Their source files are in fixed/.
- At the default inputs the ship is 176 m on the waterline and 190.1 m overall.

## Rebuild it

The notebook is generated. Change [model/ddgx.py](model/ddgx.py), not the notebook. `tools/build_native.py --model ddgx` writes the recipe in recipe/, `ntopcl` converts it to a notebook, and `tools/fixed_bodies.py` embeds the fixed bodies. Read [tools/INTERFACE.md](tools/INTERFACE.md). A rebuild needs Python with numpy, `ntopcl` and an nTop license. The recorded conversion took 530 s.

This path is separate from the Notebook API builder in ../scripts, which reconstructs the earlier concept exterior.

## Evidence and limits

- checks/ holds the recorded mesh checks of the hull, the deckhouse and the fixed bodies.
- Open item: the propellers gave an empty mesh at the 0.12 m check tolerance.
- This notebook has no publication check record. This repository ran offline pattern and container checks only. It did not open or re-run the notebook.
- The geometry is a concept exterior. It does not establish hydrostatics, structure or performance.
