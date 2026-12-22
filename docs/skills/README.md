# Engineering skill package

All **18 named skills** from the paper handoff are available in this repository.
The original package included **20 skill entries**, including **sheet-metal** and **engineering-html**.
The **ten future skills are proposals**, stored separately from executable agent instructions.

The package covers native authoring, modeling, nTop CL, studies, meshing, CFD, analysis methods, and reporting.
It does not imply that every experiment used every skill or that the skills form one executable pipeline.

## Skills added on 10 November 2026

The repository now contains **30 skill entries**. This update adds nine locally
authored nTop and engineering skills. The earlier implicit-to-STEP addition is
also listed here. The paper figures retain their original inventory scope.

| Skill | Use |
|---|---|
| [ntop-leading-edge-chine](../../.agents/skills/ntop-leading-edge-chine/SKILL.md) | Wing/fuselage chine integration, straight edges, twist, and root fairness |
| [ntop-hm-blending](../../.agents/skills/ntop-hm-blending/SKILL.md) | Constrained Holder-Minkowski field averaging, anchors, and offline checks |
| [ntop-aircraft-windscreen](../../.agents/skills/ntop-aircraft-windscreen/SKILL.md) | Planar glazing, bounded transitions, source fit, and surrounding skin fairness |
| [ntop-class-a-car-body](../../.agents/skills/ntop-class-a-car-body/SKILL.md) | Editable body shells, silhouette fitting, and surface-quality checks |
| [ntop-adjoint-optimization](../../.agents/skills/ntop-adjoint-optimization/SKILL.md) | Native geometry coupling, directional gradient checks, and constrained optimization |
| [styx-combustor](../../.agents/skills/styx-combustor/SKILL.md) | Combustor and engine study contracts, conservation, chemistry, and evidence limits |
| [unlinked-sim](../../.agents/skills/unlinked-sim/SKILL.md) | Local mechanism and control simulation, recorded traces, and a decay pilot |
| [omniverse-movies](../../.agents/skills/omniverse-movies/SKILL.md) | Storyboards, native engineering-film capture, editing, and encoded-file checks |
| [ntop-community-publishing](../../.agents/skills/ntop-community-publishing/SKILL.md) | Portable contribution packages, audits, and publication-state tracking |
| [aircraft-oml-to-step](../../.agents/skills/aircraft-oml-to-step/SKILL.md) | Previously published implicit-to-CAD reconstruction methods and synthetic checks |

Read the [publication notes](new-skills-2026-11-10.md) for dependencies,
verification scope, and public adaptations. External study implementations,
model assets, proprietary solvers, and private run records are not bundled.
The [source receipt](new-skills-2026-11-10-provenance.json) records logical filenames
and source/published hashes.

## Skill added on 12 November 2026

The repository now contains **31 skill entries**.

| Skill | Use |
|---|---|
| [ntop-surfacing](../../.agents/skills/ntop-surfacing/SKILL.md) | Primary surfaces from Spline DF sections, fair guides, compact C2 seams, details cut from the envelope, zebra and section-curvature checks |

The skill bundles a numpy reference evaluator, a recipe writer for the same graph, a four-body
native pilot, a worked example, and offline tests. Its pilot was run on build 42926 on
12 November 2026: native mesh vertices agreed with the host field within 0.08 mm on all four
bodies. The two worked cases in its references are recorded findings from separate projects.
Their models, reference drawings, and photographs are not bundled, and this update did not rerun them.
The `ntop-class-a-car-body` skill now points to it for the choice of surfaces.

## Skill added on 13 November 2026

The repository now contains **32 skill entries**.

| Skill | Use |
|---|---|
| [aircraft-units](../../.agents/skills/aircraft-units/SKILL.md) | US customary units for every airplane: span and large lengths in feet, small dimensions in inches, areas in square feet |

The skill is a presentation rule and bundles no code. The repository owner set the three units for length and area.
The related units for weight, thrust, speed, altitude and range, the 2 ft threshold between feet and inches,
and the practice of converting stored values where they are shown are the author's extension of that rule.

## Skills and their contents

| Area | Skill | Public package content |
|---|---|---|
| Authoring | [ntop-notebook-api](../../.agents/skills/ntop-notebook-api/SKILL.md) | Current build 42926 API guidance, native graphs, units, recipes, dispatch, and verification |
| Modeling | [ntop-csg-modeling](../../.agents/skills/ntop-csg-modeling/SKILL.md) | Measured native reconstruction, stock, profiles, cuts, fillets, and source fidelity |
| Assembly | [ntop-assembly-modeling](../../.agents/skills/ntop-assembly-modeling/SKILL.md) | Native part contracts, shared definitions, placements, controlled imports, and an offline pilot |
| Custom assembly | [ntop-custom-assembly](../../.agents/skills/ntop-custom-assembly/SKILL.md) | Original skill name retained; reusable implementation consolidated into assembly and CSG guidance |
| nTop CL | [run-ntop-automate](../../.agents/skills/run-ntop-automate/SKILL.md) | Headless execution, version checks, InterOp diagnostics, output validation, and recovery |
| nTop CL | [ntop-automate](../../.agents/skills/ntop-automate/SKILL.md) | JSON schemas, iterative values, grids, and container/batch contracts |
| Studies | [ntop-doe-sweep](../../.agents/skills/ntop-doe-sweep/SKILL.md) | Reproducible sampling, typed input preparation, measurements, receipts, retries, and failure analysis |
| Remote execution | [ntop-orchestrate](../../.agents/skills/ntop-orchestrate/SKILL.md) | Versioned remote actions, NDJSON tasks, artifact retrieval, and result checks |
| Interactive review | [open-ntop-gui](../../.agents/skills/open-ntop-gui/SKILL.md) | Explicit GUI launch with selected inputs and task-owned process verification |
| Meshing | [AFLR3 Mesh Generator](../../.agents/skills/aflr3-mesh-generator/SKILL.md) | Body/farfield inputs, boundary-layer choices, mesh checks, and solver format handoff |
| CFD | [Fun3D CFD Runner](../../.agents/skills/fun3d-cfd-runner/SKILL.md) | Flow and reference contracts, solver settings, convergence, output, and refine notes |
| Cloud CFD | [fun3d-gcp](../../.agents/skills/fun3d-gcp/SKILL.md) | Configured GCP access, durable transfer, measured sizing, recovery, and owned-resource lifecycle |
| High-order CFD | [ntop-nektar-cfd](../../.agents/skills/ntop-nektar-cfd/SKILL.md) | Custom integration requirements, mesh curving, solver checks, example conditions, and field analysis |
| CFD | [run-lava](../../.agents/skills/run-lava/SKILL.md) | Solver-family selection, v1.0.0 compatibility findings, mesh/BC contracts, propulsion conditions, and evidence |
| Scientific reports | [engineering-report](../../.agents/skills/engineering-report/SKILL.md) | Scripted mesh/field figures, PDF production, rendering references, and verification helpers |
| Documents | [ntop-docs-v1](../../.agents/skills/ntop-docs-v1/SKILL.md) | Evidence structure, captions, source links, limitations, and rendered HTML delivery |
| Design | [ntop-design-v1](../../.agents/skills/ntop-design-v1/SKILL.md) | Typography, colors, layouts, accessible figures, and offline template references |
| Writing | [ntop-writing-style](../../.agents/skills/ntop-writing-style/SKILL.md) | Plain technical prose, units, source status, and calibrated claims |

Additional skills already present on main:

| Skill | Contents |
|---|---|
| [ntop-sheet-metal](../../.agents/skills/ntop-sheet-metal/SKILL.md) | Analytic bends, reliefs, drafted forms, assemblies, blank estimates, and scoped tooling illustrations |
| [engineering-html](../../.agents/skills/engineering-html/SKILL.md) | Implemented offline report template, design rules, accessible controls, and evidence delivery |

## Lofting and analysis methods

These methods are part of the workflow but were not separate installed skills in the original 18-skill inventory.

| Method | Repository reference |
|---|---|
| Guide-driven conic and spline lofting | [Lofting guide](../LOFTING.md), [F-16](../../demos/f16/README.md), and [A-12](../../demos/a12/README.md) |
| Primary-surface bodies and reflection checks | [ntop-surfacing](../../.agents/skills/ntop-surfacing/SKILL.md) |
| Two-rail blade sweeps | [Propeller lessons](../PROPELLER_LEARNINGS.md) and [propeller studies](../../demos/propellers/README.md) |
| Native graph, geometry, and display verification | [Verification](../VERIFICATION.md), [API reference](../API_REFERENCE.md), and [recent lessons](../RECENT_MODELING_LEARNINGS.md) |
| Structural and buckling screens | [Civil research aircraft](../../demos/civil-research-aircraft/README.md), with its recorded failure modes and analysis limits |
| Engine cycle calculations | [Jet cycle model](../../demos/jet20/scripts/cycle.py) and [jet example](../../demos/jet20/README.md) |
| CFD field analysis | [Nektar++ postprocessing](../../.agents/skills/ntop-nektar-cfd/references/postprocessing.md) and [field figures](../../.agents/skills/engineering-report/references/flow_fields.md) |

The paper map also names the Ski-A170 beam/torsion work from the broader local inventory.
That source project is not bundled here. The figure is a workflow inventory, not a claim that every project script is redistributed.
The aircraft package preserves specific recorded revisions and reports, not a general structural-analysis solver.

## Paper handoff

- [Two-page vector PDF](paper/ntop-engineering-skills.pdf)
- [Current-skills SVG](paper/current-engineering-skills.svg) and [PNG](paper/current-engineering-skills.png)
- [Future-skills SVG](paper/proposed-engineering-skills.svg) and [PNG](paper/proposed-engineering-skills.png)
- [Captions and methods paragraph](captions.md)
- [Ten future skill briefs](future-engineering-skills.md)
- [Figure source](paper/make_diagrams.py)

The figures retain the **16 September 2026 inventory scope**: 18 named existing skills and ten future proposals.
The two additional repository skills appear in the catalog above. They do not change the figure's inventory count.
The proposed briefs include George Irving's configurator, expert airframing, propulsion, weights, S&C, loads, structural sizing, mission performance, manufacturing, and verification.
George's rules still require his contribution and review. The proposal does not claim that his expertise has already been encoded.

The figures use the nTop document design system: Aeonik headings/body, Aeonik Fono labels, blue highlights, light-grey surfaces, and thin rules.
The PDF contains selectable text and embedded font subsets. SVG lettering uses outlines with accessible labels for consistent viewing.
The PNGs are 450 dpi. Font source files are not distributed.
The [layout receipt](paper/layout-verification.json) records dimensions, fonts, label coverage, and file hashes.

The generator uses the bundled engineering-report style helper.
To reproduce the Aeonik typography, set `NTOP_REPORT_FONT_DIR` to an authorized local directory containing `aeonikvf.ttf` and `aeonikfonovf.ttf`.
The helper uses portable sans-serif and monospace fallbacks when those fonts are unavailable. It records the selected fonts in local output.
The source regenerates the vector figures and PNGs into ignored local output.

To regenerate:

```text
uv run --locked --group render python docs/skills/paper/make_diagrams.py --out .local/skill-figures
```

## Use and dependencies

Clone the repository and use its project-local `.agents/skills` directory with a compatible agent.
Read the selected `SKILL.md` and follow its linked resources. No global installation is required for repository use.
For another project, preserve the linked `docs`, `templates`, `harness`, and supporting skill resources; copying one file can break its references.

The skills package instructions and selected helpers. They do not include nTop, licenses, a compute cluster, or proprietary solver binaries.
AFLR3 requires its authorized driver and mesher. FUN3D, LAVA, and nTop Core integrations require compatible external installations.
Orchestrate requires a configured service and a matching CLI. The deployment owner supplies endpoints, identities, credentials, and resource policy.

## Adaptation and provenance

The [source receipt](source-provenance.json) records hashes and logical filenames without private source-workspace paths.
Four current public skills were preserved. Fourteen entries were added, including the custom-assembly routing entry.
The source deployment defaults, credentials, private URLs, host inventories, raw logs, binaries, and large solver outputs are excluded.
Old cloud lifecycle and download scripts are replaced by explicit deployment contracts.
The GUI launcher is replaced by the direct command with selective path handling.
The old sweep runners are replaced here by a bounded input-preparation helper and explicit run guidance.
The helper does not launch a solver, provision a fleet, or verify native results.

Public adaptations resolve source contradictions and qualify historical claims. They are not byte-for-byte private archives.
Current API documentation targets build 42926; each older recorded result keeps its own build label.
See [package verification](VERIFICATION.md) for the checks performed on this update.

## Skills added on 8 December 2026

The repository now contains **75 skill entries**. This update adds 43 skills from the consolidated skills library that are cleared for public release.

| Skill | Use |
|---|---|
| [concorde-bodies-and-meshes](../../.agents/skills/concorde-bodies-and-meshes/SKILL.md) | How to export surface meshes from the Concorde implicit model: CFD bodies for Styx, render bodies with clean thin edges, the render nacelle, body... |
| [concorde-design-study](../../.agents/skills/concorde-design-study/SKILL.md) | How the design study on the parametric Concorde model works (variants as table sets, 16 design variables, fast low-fidelity tools corrected with... |
| [concorde-field-movie](../../.agents/skills/concorde-field-movie/SKILL.md) | How the field construction movie of the Concorde is built (1985 photograph, digital remake, field lines, guides, area chart, design variables,... |
| [concorde-flight-sim](../../.agents/skills/concorde-flight-sim/SKILL.md) | How to run and verify the 6-DOF rigid-body flight simulation of the Concorde in the command-line engine of Unlinked (take-off, landing,... |
| [concorde-fun3d-rans](../../.agents/skills/concorde-fun3d-rans/SKILL.md) | How to make a high-quality body-fitted mesh of the Concorde (surface remesh, domain, AFLR3 boundary-layer volume mesh) and run FUN3D Euler or RANS... |
| [concorde-geometry-revision](../../.agents/skills/concorde-geometry-revision/SKILL.md) | How to make, record and check a new geometry revision of the Concorde model (v1 to v18 so far): table files for the ground shape and the 1 g... |
| [concorde-implicit-model](../../.agents/skills/concorde-implicit-model/SKILL.md) | How the parametric Concorde model is built as nTop implicit fields in Python (wing as thickness over a B-spline camber surface, fuselage sections,... |
| [concorde-native-notebook](../../.agents/skills/concorde-native-notebook/SKILL.md) | How the Python field graph of the Concorde model becomes a native nTop notebook (.ntop) of a revision, how the notebook is verified against the... |
| [concorde-omniverse-video](../../.agents/skills/concorde-omniverse-video/SKILL.md) | How to set up and run Omniverse Kit headless for the Concorde renders and turn them into video (Kit Python environment, USD stage build, render.py... |
| [concorde-openvsp-comparison](../../.agents/skills/concorde-openvsp-comparison/SKILL.md) | How the OpenVSP models of the Concorde are built (one from sections of the nTop model, one fitted to the scan with native parameters only), how... |
| [concorde-paper-film-reports](../../.agents/skills/concorde-paper-film-reports/SKILL.md) | How the documents of the Concorde project are built and worded: the AIAA abstract, paper and data package, the validation film and the field... |
| [concorde-remote-machines](../../.agents/skills/concorde-remote-machines/SKILL.md) | Rules and known traps for the machines of the Concorde project other than the workstation: the GCP VMs (CFD VM, render VM, Windows meshing VM),... |
| [concorde-renders](../../.agents/skills/concorde-renders/SKILL.md) | How the Concorde beauty renders and flow renders are made with Omniverse Kit (scene preparation, render bodies, glazing, livery, exterior details,... |
| [concorde-scan-fitting](../../.agents/skills/concorde-scan-fitting/SKILL.md) | How to fit a part of the parametric model to the lidar scan of G-BOAD and how to measure the distance of the scan to a model (nTop or OpenVSP),... |
| [concorde-start-here](../../.agents/skills/concorde-start-here/SKILL.md) | Map of the Concorde project (parametric nTop implicit model fitted to the lidar scan of G-BOAD, CFD, renders, design study, AIAA paper) |
| [concorde-styx-cfd](../../.agents/skills/concorde-styx-cfd/SKILL.md) | How to run and report Styx compressible CFD (styx_cs, a research solver) on a Concorde body: settings by Mach regime, reference values, local runs... |
| [cranked-kite](../../.agents/skills/cranked-kite/SKILL.md) | Model a tailless cranked-kite flying-wing aircraft (a kite planform whose trailing edge cranks inboard, with a blended center body, top inlet and... |
| [f1-car-modeling](../../.agents/skills/f1-car-modeling/SKILL.md) | Build and revise detailed F1-style cars in nTop, using measured reference geometry, native implicit construction, shape comparisons, and verified... |
| [gb300](../../.agents/skills/gb300/SKILL.md) | Connect to and work on a shared NVIDIA GB300 workstation (ssh gb300, `<gb300-ip>`, Windows 11 ARM64, 72 cores, 495 GB RAM, 256 GB GB300 GPU) |
| [mbd-drawings](../../.agents/skills/mbd-drawings/SKILL.md) | Make clean model-based-definition (MBD) drawing sheets from an implicit model - one SVG sheet per part with a true hidden-line section and end... |
| [ntop-beta-feedback](../../.agents/skills/ntop-beta-feedback/SKILL.md) | Log beta feedback about nTop's Notebook API and its agent skills to a local markdown file, privately and with no sending |
| [ntop-block-version-audit](../../.agents/skills/ntop-block-version-audit/SKILL.md) | Audit old .ntop notebooks for outdated block versions and update them through the nTop Python Console, marking every block that can't be updated... |
| [ntop-cad-reconstruction](../../.agents/skills/ntop-cad-reconstruction/SKILL.md) | Reconstruct a STEP/CAD part as native, editable nTop geometry (analytic primitives and half-spaces composed with booleans) instead of a bare... |
| [ntop-camera-paths](../../.agents/skills/ntop-camera-paths/SKILL.md) | Animate nTop's viewport camera from the Python console with ready-made moves - turntable orbit, fly along a curve in the notebook, and look at a... |
| [ntop-capture-image](../../.agents/skills/ntop-capture-image/SKILL.md) | Workaround, superseded by `ntop-view-api`; prefer that skill for any camera or screenshot work |
| [ntop-custom-blocks](../../.agents/skills/ntop-custom-blocks/SKILL.md) | Create, import, inspect and update nTop custom blocks through the Notebook API: mark a notebook's inputs and output, import it into another... |
| [ntop-implicit-to-cad](../../.agents/skills/ntop-implicit-to-cad/SKILL.md) | Rebuild an nTop implicit model as a clean STEP solid (few feature-aligned faces, closed solids, names, layers) by writing the surfaces from the... |
| [ntop-implicit-to-cad-live](../../.agents/skills/ntop-implicit-to-cad-live/SKILL.md) | Rebuild an nTop implicit body as a clean, closed STEP solid straight from the open notebook when no code version of the model exists |
| [ntop-meshing](../../.agents/skills/ntop-meshing/SKILL.md) | Choose, size, check, and export surface meshes (triangle meshes) from nTop bodies through the Notebook API - Mesh from Implicit by AT / Body / DC,... |
| [ntop-modeling](../../.agents/skills/ntop-modeling/SKILL.md) | Sequence and verify geometry built through the nTop Notebook API - build-loop workflow, boolean order, blend timing, overlap tolerances, geometry... |
| [ntop-modeling-logic](../../.agents/skills/ntop-modeling-logic/SKILL.md) | How to do implicit (field-based) modeling in nTop when your instincts come from B-rep CAD |
| [ntop-native-render](../../.agents/skills/ntop-native-render/SKILL.md) | Test saved nTop geometry rendering with native screenshot commands and scripted cameras |
| [ntop-notebook-annotation](../../.agents/skills/ntop-notebook-annotation/SKILL.md) | Add block comments, floating comments and variable renames to a .ntop notebook through the Notebook API so it explains itself in-file |
| [ntop-notebook-report](../../.agents/skills/ntop-notebook-report/SKILL.md) | Generate a custom block analysis report for a .ntop file through the Notebook API - summary counts, sections with block counts, custom blocks used... |
| [ntop-simulation](../../.agents/skills/ntop-simulation/SKILL.md) | Set up, inspect, solve, and verify mesh-based linear-static structural simulations in nTop through the Notebook API, including supports, forces,... |
| [ntop-topology-optimization](../../.agents/skills/ntop-topology-optimization/SKILL.md) | Set up and run density-based structural topology optimization in nTop, preserve connection material, inspect convergence, smooth and extract the... |
| [ntop-view-api](../../.agents/skills/ntop-view-api/SKILL.md) | Set nTop's viewport camera and save screenshots from the Python console through the `view` object (`get_camera`, `set_camera`, `screenshot`,... |
| [ntop-view-state](../../.agents/skills/ntop-view-state/SKILL.md) | Set an nTop notebook's camera, per-body visibility/colour/transparency/display style and section membership by patching the saved .ntop file... |
| [pitch-deck-theme](../../.agents/skills/pitch-deck-theme/SKILL.md) | Pitch deck theme in nTop's 2025+ brand |
| [pr-review](../../.agents/skills/pr-review/SKILL.md) | Review a pull request, branch, or working diff and post the findings as a GitHub review |
| [screenshot-gif](../../.agents/skills/screenshot-gif/SKILL.md) | Migrated source command `screenshot-gif` |
| [socratic-tutor](../../.agents/skills/socratic-tutor/SKILL.md) | Structured Socratic tutoring when the user explicitly asks to be taught, quizzed, or drilled to mastery on a topic: diagnostic placement, a skill... |
| [technical-product-film](../../.agents/skills/technical-product-film/SKILL.md) | Plan, build, review and revise a short product or engineering film as code, with frames rendered by scripts and assembled with FFmpeg |

The Concorde skills describe a parametric nTop model of the aircraft fitted to a lidar scan, with CFD, renders and a design study. They name files in that project's own repository, which is not part of this checkout. Machine names, network addresses, cloud project and bucket names, and staff contacts in the infrastructure skills (gb300, concorde-remote-machines) are placeholders. The ntop-notebook-api skill gains four reference files and helper scripts that the new skills link to. Existing skills in this repository were not changed.

## Skills refreshed on 22 December 2026

The skill count stays at **75**. Eight skills that share text with the team skills repository were brought up to its 14 December 2026 state, which its maintainers checked against nTop 6.6.1-rc. This repository did not re-run those checks.

| Skill | What changed |
|---|---|
| ntop-notebook-api | Enum and `real_field` inputs set directly from 6.6. `batch_probe.py` sets its length unit directly and `summarize_graph.py` prints enum values. The main text gains a short section on builds after 42926. |
| ntop-modeling | The main text is shorter and covers sequencing and judgment; block behaviour and field modeling detail moved into its references. |
| ntop-modeling-logic | Draft by a position-dependent offset, the Rounded blend at radius 0, zeros that do not cross, and field-based draft and undercut checks. |
| ntop-view-api | Display section: `view.set_color_rgb()` and `view.set_display_style()`. |
| ntop-view-state, ntop-cad-reconstruction, ntop-meshing, ntop-block-version-audit | Corrections for 6.6 and for facts found wrong in the team audit. |

Text that exists only in this repository was kept. The release labels in each skill's front matter were not changed.
