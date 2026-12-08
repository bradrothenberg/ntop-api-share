# Verified topology-optimization API patterns

Observed on nTop 6.4.0-rc. Confirm live signatures, exact inputs, defaults, enums, and consumer states. Use the shared Notebook API skill for mechanics.

| Purpose | Observed identifier |
| --- | --- |
| Compliance response | `structural_compliance_design_response<list<boundary_condition>,region>` |
| Objective | `opt_objective<optimization_objective_enum,list<design_response>,list<real>>` |
| Volume constraint | `ntoptoolkits.topology_optimization.volume_fraction_constraint<real>[1.1.0]` |
| Explicit FE region | `fe_region_by_implicit<fe_mesh,fe_region_enum,implicit,bool,real,text>[5.52.0]` |
| Passive constraint | `passive_region_constraint<region>` |
| Optimizer | `topology_optimization<fe_model,optimization_objective,list<optimization_constraint>,integer,real,real,real_field,integer,real,real_field,real_field>[1.1.0]` |
| Density extraction | `implicit_topopt<topology_optimization_result,real,integer,integer>` |
| Smoothing | `smoothen_body<implicit,real,integer,interpolation_enum,bounding_box,blending_side_enum>[1.4.0]` |
| History export | `export_topology_optimization_history<file_path,topology_optimization_result>[1.1.0]` |

For AT, volume diagnostics, connectivity, and FE verification, use [simulation API patterns](../../ntop-simulation/references/api-patterns.md).

## Cases, objective, and volume

Populate compliance response's typed `Load Case` with named conditions. Feed the response through a typed list into objective `Responses`. Keep baseline/optimization/final cases physically consistent. Use separate responses for separate operating cases where appropriate.

Objective `Goal` uses Optimization Objective Enum: 0 = Minimize, 1 = Maximize. Optional weights need deliberate scaling for unlike responses or very different case magnitudes; equal numbers do not imply balanced contributions.

The single-value volume toolkit block used `Value` and defines a less-than-or-equal constraint. It is not a Volume Fraction Response or an equality target for the physical extracted solid.

## Passive cells: observed failure and repair

A `virtual_region_by_implicit<implicit,bool,real,virtual_domain,text>[5.52.0]` connected to the passive constraint without a wire-time type error, but the nested constraint failed:

> Region must only contain volumetric elements.

An explicit `fe_region_by_implicit` worked using the **same mesh as the optimizer**, Entity = Cells, the preservation envelope, and a suitable tolerance. Its inputs were `Mesh`, `Entity`, `Body`, `Reverse`, `Tolerance`, `Name`; it exposes `element count`.

The documented FE Interior Region Enum maps 0 = Beams, 1 = Shells, 2 = Cells; the live token is `fe_region_enum`. Do not generalize this observation into a claim that all virtual regions are unsupported. Verify the concrete consumer/entity family.

The named wrapper was dirty while its nested constraint was failed. Inspect the nested consumer: an accepted wire and built selector do not prove a usable passive constraint.

## Settings and convergence evidence

Observed inputs: `Model`, `Objective`, `Constraints`, `Max Iterations`, `Min Objective Change`, `Min Density Change`, `Boundary Penalty`, `Save Increment`, `Move Limit`, `Filter Size`, `Initial Density`. Field constants need the shared API's dimensioned scalar pattern where applicable.

Properties include `iterations`, `saved iterations`, `density`, and model/case counts. Read scalar diagnostics using the simulation reference's computed-property pattern when necessary.

Exported history contained iteration, objective, a volume constraint, and maximum change. Inspect actual columns; do not assume every constraint/criterion appears or has the same numbering in another model. Objective-change convergence may stop a run while density changes remain appreciable; report the criterion supporting completion.

Choose `Save Increment` from the need to inspect evolution and expected artifact size rather than storing every iteration automatically.

## Extraction and smoothing

`implicit_topopt` inputs were `Result`, `Threshold`, `Iteration`, `Domain Index`. Verify documented last-iteration/first-domain defaults rather than hard-coding indices blindly.

Smoothen Body used `Body`, `Grid Size`, `Smooth Iterations`, `Interpolation Type`, `Domain`, `Extrapolation`. Supply a finite domain bounding box when needed to avoid sampling excessively large extents. Interpolation Enum: Linear = 0, Cubic = 1. Blending Side Enum: Outside = 0, Inside = 1. Extrapolation matters when a domain is supplied. Follow shared enum fallback/logging rules.

The originating example used 0.5 mm grid spacing, 3 smoothing passes, and cubic interpolation before restoring collars and trimming. Select these settings from current feature scale and budget; do not treat them as universal defaults.

## Official references

- [Topology Optimization](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/optimization/optimization/topology-optimization)
- [Optimization Objective Enum](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/enums/optimization-objective-enum)
- [FE Interior Region Enum](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/enums/fe-interior-region-enum)
- [FE Region by Body](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/structures/utilities/fe-region-by-body)
- [Volume Fraction Constraint](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/optimization/constraints/volume-fraction-constraint)
- [History export](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/optimization/exchange/export-topology-optimization-history)
