# Accepted isolated bulkhead

The user explicitly accepted this geometry on 2026-09-15:
https://cad.onshape.com/documents/3b51cc4833ca99a936b55bc2/v/2713411eec0fd80ef865ac3d/e/31cf2d213c5033639adb14a3

Example dimensions (not universal design requirements): 16 mm central web; 55 mm total OML cap depth; 19.5 mm rib projection per face; 5 mm plain blade ribs; 7 columns and 6 rows; 1 mm all-edge rounds. Opening collar outer ellipse semiaxes exceed the protected ellipse by 12 mm; this is not an exact normal-offset wall thickness.

The source builds both collars and blades to the same axial cap planes. At the recorded parameters, native regeneration succeeded in 10.489 seconds client round trip. Independent evaluation found one solid, zero non-smooth edges, overall axial depth 55 mm, and zero overlap with each of two separate 200 mm deep aperture probes. Native image inspection confirmed perimeter tabs had disappeared.

Source demonstrates screenshot-derived fuselage dimensions and protected access openings. It is an isolated blank: connector machining, assembly clearance, material, tolerances and load qualification are not established by this example. Propagating it into an aircraft requires fresh checks after all fitting operations.

Earlier failure: independently specified 40 mm rib projections exceeded the 55 mm overall perimeter-cap depth. Another earlier failure used capped rib sections resembling I-beams. The accepted correction is a shared cap-depth parameter and simple blades, not cosmetic removal of visible lines.

## Integration lessons from the aircraft revision

The accepted isolated blank does not by itself validate its installation. The aircraft's wing splice plates remove local bulkhead material; symmetric stringer mounting holes may have no parent support on the outboard side. Select a deliberate supported pattern and reject locations without the required ligament. An asymmetric mounting pattern can be valid geometrically, but requires its own load analysis.

Adding integral mounting-pad stock across an existing splice seat creates overlapping solids. Preserve the named mating parts. Use explicitly designed pads where they can belong to one parent; use separately modeled stand-offs when the stack requires separate assembly pieces. Drill the intended named bearing stack and verify hardware clearance afterwards. Do not blanket-subtract all nearby structure to conceal a collision.

A blanket 0.3 mm fillet on the post-machined bulkheads failed in the integration experiment. Targeted 0.25 mm finishing of convex circular bores succeeded. This does not establish that all final interfaces are finished. Report remaining sharp edges and classify the required treatment instead of reusing the blank's zero-sharp-edge result.
