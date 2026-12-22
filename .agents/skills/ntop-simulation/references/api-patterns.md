# Verified structural API patterns

Observed on nTop 6.4.0-rc. Recheck live availability, exact names, defaults, and enums. This is a lookup aid, not an executable recipe or complete registry.

| Purpose | Observed identifier |
| --- | --- |
| Adaptive surface tessellation | `mesh_by_adaptive_tets<implicit,real_field,bool,bool>[6.2.0]` |
| Volume mesh from surface | `vki_volume_mesh<mesh,real_field,real,list<point>>[1.2.0]` |
| Volume to FE mesh | `fe_volume_mesh<volume_mesh,geometric_order_enum>` |
| Elasticity | `isotropic_elastic_property<real_field,real_field>` |
| Material | `isotropic_material<list<isotropic_material_property>,real_field>` |
| Material assignment | `solid_attribute<material,frame,implicit>` |
| Solid domain | `solid_domain<fe_mesh,list<solid_attribute>>` |
| Simulation model | `simulation_model<list<fe_domain>,list<connector>>` |
| Boundary selector | `virtual_boundary_by_implicit<implicit,bool,real,virtual_domain,text>[5.52.0]` |
| Restraint | `displacement_restraint<boundary,real,real,real,real,real,real,frame>` |
| Total force | `force<boundary,vector,frame>` |
| Rigid remote moment | `point_moment<point,boundary,vector,frame>` |
| Static analysis | `static_analysis<fe_model,list<boundary_condition>>` |
| Displacement evaluation | `evaluate_field<vector_field,point>` |
| Displacement point map | `displacement_point_map<analysis_result,integer>` |
| Volume/mass | `mass_properties<implicit,real_field,real>[1.1.0]` |
| Connected components | `split_mesh<mesh>[1.1.0]` |

The newer Point Moment overload adds `fe_coupling_enum` for rigid/flexible transfer. Discover its current signature and documented labels. The legacy four-input overload above was verified as rigid; do not describe it as flexible.

## Exact inputs and diagnostics

- AT's live parameter was **`Tolerance ` with a trailing space**. Other inputs were `Body`, `Sharpen`, `Remesh`. Discover live names; a future build may fix this. Tolerance is a scalar field; use the shared API skill's dimensioned scalar connection.
- The newest AT overload (`[6.4.0]`) adds `Low Face Count`, `Max. Edge Length`, `Remesh Surf. Proj.`, `Remesh Sag Refine`, `Remesh Anisotropic`, `Remesh Feature Align` and `Component Min. Size`. With Sharpen on, triangle count comes from sharpening, not Tolerance: `Remesh` on plus `Max. Edge Length` 3 mm cut ~472 k to ~90 k triangles, still closed and manifold. `Max. Edge Length` with `Remesh` off *raised* the count (to 1.48 M). Reported on 6.4.0.
- Volume-mesh inputs were `Domain`, `Edge Length`, `Growth Rate`, `Preserved Nodes`. Actual counts can be much larger than the edge target suggests.
- FE Volume Mesh used `Discretization` and `Geometric Order`. The similarly named toolkit block has different inputs.
- Static analysis uses `Model` and typed `Load Case`. Its `displacement` property feeds Evaluate Field's `Vector Field`; evaluate at actual material, not a bore center.
- Static point-map extraction succeeded with `Step Number = 0`. Prefer current documented/default last-step behavior; do not assume one-based indexing.

Properties unavailable through a direct getter were exposed with a small computation wrapped in a variable: integer plus zero for counts, real times dimensionless one for volume, boolean XOR false for topology flags. This worked for counts, volume, component count, closure, manifoldness, and orientation. Keep only useful diagnostics and follow the shared fan-out rules.

Split Mesh exposes `size`. Mesh properties include `closed`, `edge manifold`, `vertex manifold`, `oriented`, `self-intersecting`, and counts. Some topology diagnostics are expensive; choose what supports the conclusion.

## Units and enum caveats

Observed geometric order: 0 = linear, 1 = quadratic. Confirm current mappings and use the shared API's enum fallback and logging rules.

Density reported `kg/m3`, but `add_real_variable` rejected both `kg/m3` and `kg/m^3` in this trial. Dimensioned mass divided by dimensioned volume worked. Force times length also produced a valid moment without guessing compound-unit syntax. Explain such workarounds; do not claim all compound units are unsupported.

Importing a recipe inside `paused_updates()` failed with `Cannot import a recipe while updates are paused: the pause is held on the notebook that is open now. Resume first.` Import small required enum seeds before the batch. A standalone `unit_length_enum` seed also failed; the generic recipe pattern is not proven for every enum type.

## Official references

- [Static Analysis](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/structures/analysis/static-analysis)
- [Point Moment and coupling](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/structures/boundary-conditions/point-moment)
- [Mesh from Implicit by AT](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/utilities/conversion/mesh-from-implicit-by-at)
- [Split Mesh](https://docs.ntop.com/Product-Documentation/ntop/block-documentation/blocks/modeling/utilities/split-mesh)

Use nTopDocs MCP when available for current definitions, then confirm identifiers/names live. Documentation access does not itself authorize submitting feedback or other external writes.
