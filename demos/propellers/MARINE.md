# Marine screw with ogive and splined drive

This recorded native study measures 3046.585 mm swept diameter. The authored reference scale is 3048 mm. It is a custom ship-scale mating concept, not a released vessel or gearbox interface.

Three copies of one continuous native Sweep along Two Rails form the return loops. The guides and foil are cubic curves. The NACA 66-derived CST section has 14% thickness and 2% camber. The outer return has no joined sweep ends or radial clipping.

The barrel is 914.4 mm in diameter and 2072.64 mm long. The forward and aft root chords have the same 59.48 degree baseline projected inclination. Edit **Forward root twist trim** and **Aft root twist trim** in the native graph. Both start at zero degrees. Quintic weights blend these changes smoothly along the rail and rotate the starting profile consistently. The sampled trim checks cover -10 to +10 degrees.

R5 retains the same physical leading-edge coordinate through the complete return. It does not negate the aft chord direction. The declared rotation is counterclockwise viewed from aft, with relative axial inflow toward +Z. The three inspected inner edges have no pointed fold. The final propeller mesh has 818,332 triangles and is one watertight component. No component filtering is required for this revision.


## Flush aft seating shoulder

R5 removes the root-blend protrusion with a native annular finishing cut after the smooth union. The seat remains at z = 976.32 mm. The locating spigot retains its 434.2 mm nominal radius. The tool is confined to the 122 mm seating band and a 506 mm outer radius. The 14.441 mm former bump is removed; maximum measured mesh rise above the seat is 0.008491 mm. All 72 native circumference checks pass. The eight hardware export hashes are unchanged. See [the shoulder audit](evidence/marine_prop_r5_shoulder_validation.json).

## Separate mechanical parts

- An 850 mm tangent-ogive cover with a 20 mm normal wall and a 60 mm locating skirt.
- Eight recessed radial M16 screw envelopes for the cover. Their heads remain inside the barrel cylinder.
- A custom 24-tooth internal spline cartridge, with 288 mm pitch diameter, 30 degree pressure angle, and 600 mm engagement.
- Four outer cartridge keys and matching barrel pockets for torque transfer.
- A matching reference shaft with a forward thrust shoulder.
- An aft thrust washer, castellated retaining nut, and transverse lock bolt for axial retention.

The cover screws retain the fairing separately from the propeller thrust load. The spline clearance is a measured nominal 0.496 to 0.638 mm at the sampled profile vertices. This is not an ISO or DIN fit designation. The tooth flanks use a sampled involute construction with an authored truncated addendum.

All nine part exports are single watertight meshes with consistent winding and positive volume. Native geometry and mesh checks do not establish load capacity, fatigue life, balance, corrosion resistance, preload, sealing, hydrodynamic efficiency, cavitation margin, or quiet operation. Thread helices and manufacturing tolerances remain to be released against a vessel shaft drawing.

## Reproduce

```powershell
uv run --locked python demos/propellers/scripts/replay.py --case marine_prop
```

The saved graph includes the root controls, smooth sweep, complete mechanism, and nine STL exports. Run the generated import script in an empty task-owned licensed nTop notebook. Public path preparation and graph checks run offline. Large native caches and STL files are generated in ignored local output.

The report includes nine native views, including matched shoulder close-ups, plus a labeled PyVista edge diagnostic of the exported native mesh. The 121-station saved-graph regression and seven trim settings have no reversed leading-edge stations. All 28 native inside/outside section probes passed. See [the gallery](reports/index.html#marine_prop) and [measurements](evidence/marine_prop_validation.json).

## Sources and assumptions

- [Sharrow Marine](https://www.sharrowmarine.com/) supplies visual proportion context, not recovered proprietary dimensions.
- [ITTC Propulsor Committee](https://ittc.info/media/2388/report-of-the-propulsor-committee.pdf) supplies the initial benchmark and normalized section context.
- [NASA nose-cone geometry](https://www.nasa.gov/wp-content/uploads/2016/02/sl_video_instruction_book.pdf) supplies the tangent-ogive construction.
- [KHK gear geometry](https://khkgears.net/gear-knowledge/gear-technical-reference/calculation-gear-dimensions/) supplies involute construction principles.
- [SOLAS installation drawing](https://www.solas.com/proimages/download/RBX_203.pdf) supplies a conventional separation of spline drive and axial retention. It does not define this custom ship-scale fit.

The public package excludes supplied reference photographs. All new dimensions, spline details, fastener envelopes, and loop laws are authored choices.

## Native notebook

The R5 native notebook is about 119 MB, which is too large for this repository. Download it from the [community package](https://github.com/nTopology/Utilities-community/tree/main/packages/bradrothenberg/marine-return-loop-propeller-r5). The recipe in inputs/marine_prop.json is the saved graph of that notebook.
