# Manual fix log - ntop-block-version-audit

Blocks the skill could not update by itself, and how they were fixed by hand.
Read this before changing the skill. Identifiers and reason codes only: no file names, paths or values.

## 2026-11-18 - notebook_has_failing_function - set_body_name
<!-- key: set_body_name<implicit,text>[5.42.0]|set_body_name<implicit,text>[5.51.0]|notebook_has_failing_function -->
- **nTop:** 6.4.3
- **From:** `set_body_name<implicit,text>[5.42.0]`
- **To:** `set_body_name<implicit,text>[5.51.0]`
- **Status / code:** NOT_UPDATABLE / notebook_has_failing_function
- **Where:** auto block (nTop upgraded it on open; the save was skipped)
- **Count:** 1 block(s) in 1 file(s)
- **Why the skill stopped:** not saved: nTop would ask "...". Missing toolkit block: mesh_to_convergent_brep<implicit,implicit,real_field,bool,list<implicit>,real_field,bool,real,bool,real,text,bool,file_path>[6.2.0]
- **Manual fix:** _pending: ask the user how they fixed it in the GUI_
- **Skill improvement idea:** _pending_ (possible: offer "Save Anyway" behaviour as an opt-in once the API can save without the modal)

## 2026-11-18 - notebook_has_failing_function - boolean_union
<!-- key: boolean_union<blend_enum,real_field,list<implicit>>[1.1.0]|boolean_union<blend_enum,real_field,list<implicit>>[5.44.0]|notebook_has_failing_function -->
- **nTop:** 6.4.3
- **From:** `boolean_union<blend_enum,real_field,list<implicit>>[1.1.0]`
- **To:** `boolean_union<blend_enum,real_field,list<implicit>>[5.44.0]`
- **Status / code:** NOT_UPDATABLE / notebook_has_failing_function
- **Where:** nested block
- **Count:** 3 block(s) in 1 file(s)
- **Why the skill stopped:** not saved: nTop would ask "...". Missing: "..." (no function)
- **Manual fix:** none needed: false positive. The guard flagged an embedded image ("Bitmap", no function, builds e_OK) as a failing function.
- **Skill improvement idea:** DONE 2026-11-18: guard now only counts blocks whose build fails with "Unknown block". Rerun this file.

## 2026-11-18 - notebook_has_failing_function - boolean_intersect
<!-- key: boolean_intersect<blend_enum,real_field,list<implicit>>|boolean_intersect<blend_enum,real_field,list<implicit>>[5.44.0]|notebook_has_failing_function -->
- **nTop:** 6.4.3
- **From:** `boolean_intersect<blend_enum,real_field,list<implicit>>`
- **To:** `boolean_intersect<blend_enum,real_field,list<implicit>>[5.44.0]`
- **Status / code:** NOT_UPDATABLE / notebook_has_failing_function
- **Where:** nested block
- **Count:** 3 block(s) in 1 file(s)
- **Why the skill stopped:** not saved: nTop would ask "...". Missing: "..." (no function)
- **Manual fix:** none needed: false positive. The guard flagged an embedded image ("Bitmap", no function, builds e_OK) as a failing function.
- **Skill improvement idea:** DONE 2026-11-18: guard now only counts blocks whose build fails with "Unknown block". Rerun this file.

## 2026-11-18 - notebook_has_failing_function - intersect_meshes
<!-- key: intersect_meshes<list<mesh>,real>[6.2.0]|intersect_meshes<list<mesh>,real>[6.3.0]|notebook_has_failing_function -->
- **nTop:** 6.4.3
- **From:** `intersect_meshes<list<mesh>,real>[6.2.0]`
- **To:** `intersect_meshes<list<mesh>,real>[6.3.0]`
- **Status / code:** NOT_UPDATABLE / notebook_has_failing_function
- **Where:** var_inner block
- **Count:** 3 block(s) in 2 file(s)
- **Why the skill stopped:** not saved: nTop would ask "...". Missing: "..." (intersect_meshes<list<mesh>,real>[6.2.0]), "..." (split_welded_mesh<mesh,real>[6.2.0]), "..." (split_welded_mesh<mesh,real>[6.2.0]), "..." (intersect_meshes<list<mesh>,real>[6.2.0])
- **Manual fix:** (user, 2026-11-18) added a fresh 6.3.0 block from search, rewired its inputs by hand (Meshes list / Mesh), left the optional input unset, then deleted the old 6.2.0 block. The 6.2.0 pre-release version is gone from 6.4.3, so nTop reports it as "Unknown block" and the GUI has no Update button for it.
- **Skill improvement idea:** DONE 2026-11-18: the removed block still lists placeholder inputs ("Input 0 (<source>)", "Input 1 (unknown)") with readable wires, so the script now maps them by position, swaps failing blocks first, and saves only when none are left. Unset optional inputs (which raise in get_block_input_meta) count as empty when the recipe shows nothing stored. Rerun to confirm.

## 2026-11-18 - notebook_has_failing_function - split_welded_mesh
<!-- key: split_welded_mesh<mesh,real>[6.2.0]|split_welded_mesh<mesh,real>[6.3.0]|notebook_has_failing_function -->
- **nTop:** 6.4.3
- **From:** `split_welded_mesh<mesh,real>[6.2.0]`
- **To:** `split_welded_mesh<mesh,real>[6.3.0]`
- **Status / code:** NOT_UPDATABLE / notebook_has_failing_function
- **Where:** var_inner block
- **Count:** 3 block(s) in 2 file(s)
- **Why the skill stopped:** not saved: nTop would ask "...". Missing: "..." (intersect_meshes<list<mesh>,real>[6.2.0]), "..." (split_welded_mesh<mesh,real>[6.2.0]), "..." (split_welded_mesh<mesh,real>[6.2.0]), "..." (intersect_meshes<list<mesh>,real>[6.2.0])
- **Manual fix:** (user, 2026-11-18) added a fresh 6.3.0 block from search, rewired its inputs by hand (Meshes list / Mesh), left the optional input unset, then deleted the old 6.2.0 block. The 6.2.0 pre-release version is gone from 6.4.3, so nTop reports it as "Unknown block" and the GUI has no Update button for it.
- **Skill improvement idea:** DONE 2026-11-18: the removed block still lists placeholder inputs ("Input 0 (<source>)", "Input 1 (unknown)") with readable wires, so the script now maps them by position, swaps failing blocks first, and saves only when none are left. Unset optional inputs (which raise in get_block_input_meta) count as empty when the recipe shows nothing stored. Rerun to confirm.

## 2026-11-18 - PARTIAL - boolean_union
<!-- key: boolean_union<blend_enum,real_field,list<implicit>>[1.1.0]|boolean_union<blend_enum,real_field,list<implicit>>[5.44.0]|PARTIAL -->
- Seen again: 2026-11-18, nTop 6.4.3, 2 block(s) in 1 file(s)
- **nTop:** 6.4.3
- **From:** `boolean_union<blend_enum,real_field,list<implicit>>[1.1.0]`
- **To:** `boolean_union<blend_enum,real_field,list<implicit>>[5.44.0]`
- **Status / code:** PARTIAL / PARTIAL
- **Where:** nested block
- **Count:** 2 block(s) in 1 file(s)
- **Why the skill stopped:** MANUAL: set "..." to option #2 in the GUI (now option #0; the console cannot set this input)
- **Manual fix:** _pending: ask the user how they fixed it in the GUI_
- **Skill improvement idea:** _pending_

## 2026-11-18 - custom_block_internal - boolean_intersect
<!-- key: boolean_intersect<blend_enum,real_field,list<implicit>>|boolean_intersect<blend_enum,real_field,list<implicit>>[5.44.0]|custom_block_internal -->
- Seen again: 2026-11-18, nTop 6.4.3, 2 block(s) in 1 file(s)
- **nTop:** 6.4.3
- **From:** `boolean_intersect<blend_enum,real_field,list<implicit>>`
- **To:** `boolean_intersect<blend_enum,real_field,list<implicit>>[5.44.0]`
- **Status / code:** NOT_UPDATABLE / custom_block_internal
- **Where:** var_inner block inside a custom block
- **Count:** 2 block(s) in 1 file(s)
- **Why the skill stopped:** 
- **Manual fix:** _pending: ask the user how they fixed it in the GUI_
- **Skill improvement idea:** _pending_

## 2026-11-18 - PARTIAL - intersect_meshes
<!-- key: intersect_meshes<list<mesh>,real>[6.2.0]|intersect_meshes<list<mesh>,real>[6.3.0]|PARTIAL -->
- **nTop:** 6.4.3
- **From:** `intersect_meshes<list<mesh>,real>[6.2.0]`
- **To:** `intersect_meshes<list<mesh>,real>[6.3.0]`
- **Status / code:** PARTIAL / PARTIAL
- **Where:** var_inner block
- **Count:** 2 block(s) in 1 file(s)
- **Why the skill stopped:** direct variable reconnect refused (The request to clear parameter "..." of block "..." was not carried out.); used rename fallback || MANUAL: set "..." to 0.0 (recipe internal value, dimension length) in the GUI (now unknown; the console cannot set this input)
- **Manual fix:** not needed any more.
- **Skill improvement idea:** DONE 2026-11-18: recipe numbers are SI (m, rad); for a plain real input the script converts (0.001 -> 1 mm) and sets it.

## 2026-11-18 - rewire_failed - intersect_meshes
<!-- key: intersect_meshes<list<mesh>,real>[6.2.0]|intersect_meshes<list<mesh>,real>[6.3.0]|rewire_failed -->
- Seen again: 2026-11-18, nTop 6.4.3, 1 block(s) in 1 file(s)
- **nTop:** 6.4.3
- **From:** `intersect_meshes<list<mesh>,real>[6.2.0]`
- **To:** `intersect_meshes<list<mesh>,real>[6.3.0]`
- **Status / code:** NOT_UPDATABLE / rewire_failed
- **Where:** var_inner block
- **Count:** 1 block(s) in 1 file(s)
- **Why the skill stopped:** Block "..." has no property named "...".
- **Manual fix:** see the list_item_reference entry for the same block.
- **Skill improvement idea:** SUPERSEDED 2026-11-18: list-item references ([0]) cannot be created by connect_block_property, and a variable's slot cannot be cleared or refilled from the console, so these now stop early as list_item_reference before any edit.

## 2026-11-18 - failing_block_not_replaced - intersect_meshes
<!-- key: intersect_meshes<list<mesh>,real>[6.2.0]|intersect_meshes<list<mesh>,real>[6.3.0]|failing_block_not_replaced -->
- Seen again: 2026-11-18, nTop 6.4.3, 2 block(s) in 2 file(s)
- Seen again: 2026-11-18, nTop 6.4.3, 2 block(s) in 2 file(s)
- **nTop:** 6.4.3
- **From:** `intersect_meshes<list<mesh>,real>[6.2.0]`
- **To:** `intersect_meshes<list<mesh>,real>[6.3.0]`
- **Status / code:** NOT_UPDATABLE / failing_block_not_replaced
- **Where:** var_inner block
- **Count:** 2 block(s) in 2 file(s)
- **Why the skill stopped:** not saved: replacing the unknown block "..." failed (rewire_failed), and nTop would ask "..." on any save
- **Manual fix:** _pending: ask the user how they fixed it in the GUI_
- **Skill improvement idea:** _pending_

## 2026-11-18 - failing_block_not_replaced - split_welded_mesh
<!-- key: split_welded_mesh<mesh,real>[6.2.0]|split_welded_mesh<mesh,real>[6.3.0]|failing_block_not_replaced -->
- Seen again: 2026-11-18, nTop 6.4.3, 2 block(s) in 1 file(s)
- Seen again: 2026-11-18, nTop 6.4.3, 2 block(s) in 1 file(s)
- **nTop:** 6.4.3
- **From:** `split_welded_mesh<mesh,real>[6.2.0]`
- **To:** `split_welded_mesh<mesh,real>[6.3.0]`
- **Status / code:** NOT_UPDATABLE / failing_block_not_replaced
- **Where:** var_inner block
- **Count:** 2 block(s) in 1 file(s)
- **Why the skill stopped:** not saved: replacing the unknown block "..." failed (rewire_failed), and nTop would ask "..." on any save
- **Manual fix:** _pending: ask the user how they fixed it in the GUI_
- **Skill improvement idea:** _pending_

## 2026-11-18 - rewire_failed - split_welded_mesh
<!-- key: split_welded_mesh<mesh,real>[6.2.0]|split_welded_mesh<mesh,real>[6.3.0]|rewire_failed -->
- Seen again: 2026-11-18, nTop 6.4.3, 1 block(s) in 1 file(s)
- **nTop:** 6.4.3
- **From:** `split_welded_mesh<mesh,real>[6.2.0]`
- **To:** `split_welded_mesh<mesh,real>[6.3.0]`
- **Status / code:** NOT_UPDATABLE / rewire_failed
- **Where:** var_inner block
- **Count:** 1 block(s) in 1 file(s)
- **Why the skill stopped:** Block "..." has no property named "...".
- **Manual fix:** see the list_item_reference entry for the same block.
- **Skill improvement idea:** SUPERSEDED 2026-11-18: list-item references ([0]) cannot be created by connect_block_property, and a variable's slot cannot be cleared or refilled from the console, so these now stop early as list_item_reference before any edit.

## 2026-11-18 - list_item_reference - intersect_meshes
<!-- key: intersect_meshes<list<mesh>,real>[6.2.0]|intersect_meshes<list<mesh>,real>[6.3.0]|list_item_reference -->
- **nTop:** 6.4.3
- **From:** `intersect_meshes<list<mesh>,real>[6.2.0]`
- **To:** `intersect_meshes<list<mesh>,real>[6.3.0]`
- **Status / code:** NOT_UPDATABLE / list_item_reference
- **Where:** var_inner block
- **Count:** 1 block(s) in 1 file(s)
- **Why the skill stopped:** variable "..." is used by list-item references (e.g. "..."[0]) from "...", "..."; the console cannot recreate those, so swapping would empty them
- **Manual fix:** (user, 2026-11-18, same notebook family) added the 6.3.0 block from search, put it in place of the old one, rewired, deleted the old 6.2.0 block. The GUI can fill an existing variable's slot, so the list-item references survive.
- **Skill improvement idea:** blocked on the API: needs either replacing a variable's content in place (clear_block_input / connect into a variable's Input are refused) or creating list-item references ("[0]"). Then this case becomes a normal swap.

## 2026-11-18 - list_item_reference - split_welded_mesh
<!-- key: split_welded_mesh<mesh,real>[6.2.0]|split_welded_mesh<mesh,real>[6.3.0]|list_item_reference -->
- **nTop:** 6.4.3
- **From:** `split_welded_mesh<mesh,real>[6.2.0]`
- **To:** `split_welded_mesh<mesh,real>[6.3.0]`
- **Status / code:** NOT_UPDATABLE / list_item_reference
- **Where:** var_inner block
- **Count:** 1 block(s) in 1 file(s)
- **Why the skill stopped:** variable "..." is used by list-item references (e.g. "..."[0]) from "...", "..."; the console cannot recreate those, so swapping would empty them
- **Manual fix:** (user, 2026-11-18, same notebook family) added the 6.3.0 block from search, put it in place of the old one, rewired, deleted the old 6.2.0 block. The GUI can fill an existing variable's slot, so the list-item references survive.
- **Skill improvement idea:** blocked on the API: needs either replacing a variable's content in place (clear_block_input / connect into a variable's Input are refused) or creating list-item references ("[0]"). Then this case becomes a normal swap.
