# Domino P4 hardware workflow

The native assembly is [domino-p4-electronics.FCStd](../../mechanical/domino-p4-electronics.FCStd). Use one writer per revision. Keep the assembly unpowered until the [open design checks](p4-design-gaps.md) are resolved.

Run `P4_PAUSED=1 python3 -B tools/p4.py status` from the repository root to list installed board and assembly hashes. The engineering tools write outside the checkout under `~/.domino` by default. Set `DOMINO_HOME` to a dedicated absolute directory outside the checkout to override it. Keep sources and temporary exports separate.

## 1. Decide what hardware is needed

Run `python3 -B tools/p4.py review --strict --architecture --board Panel51` before custom design. See `review --json` for every finding. Register a new candidate under boards in [p4-review.json](p4-review.json) with proposal true before layout. Compare the stock carrier, off-the-shelf modules, existing headers, and smallest viable custom design per function. Include the mated assembly and service loop in cost, power, volume, assembly, service, availability and part count. Record the gap, minimum, justification, reviewer, comparison, hash of the PCB when present and source path and SHA-256 in basis. Reuse keeps the custom design on hold. Only a reviewed decision of “custom justified” clears that part of the gate. A passing form still needs human review.

For each connector document both exact mates, stocked ready-made cable SKU, keying, ratings, signal assignment, insertion and tool access. Prefer existing UNO Q headers, compact keyed connections with no custom crimping and screwdriver-clamped power where appropriate. Reject impractical size, routing and service requirements before layout. Only the 13 installed projects in the board inventory belong in this checkout. Store retired project sources separately.

## 2. Record a revision

Record the source revision, affected components, expected behavior and measured failure before editing. Reopen the saved design, repeat the failed case and verify the negative control. Obtain independent review before accepting a change.

## 3. Check at the right stage

Run `python3 -B tools/p4.py plan integrated` to see the queue. Substitute run for plan to execute. Explicitly set P4_PAUSED=1 on plan/run during a hold. A skipped queue proves nothing. Do not invoke standalone checks during a requested pause.

| Stage | Work |
|---|---|
| architecture | Review all design decisions before custom work |
| selection | Audit decisions and evidence across the register |
| implementation | No automatic sweep. Use --only with an authorized targeted check |
| routed | After full routing, run strict ERC on 14 projects and DRC with schematic parity on all 13 installed boards |
| integrated | Check saved FreeCAD geometry, layout, service, installation, prints, cables, board inventory and 61 poses |
| release | Combine register, routed and integrated. Keep independent C06, other boards, electrical, physical and release reviews open until proven |

Run --force only for a specific diagnostic. Direct producers must exit successfully with complete positive markers and no detected exceptions. Preserve raw failures, actual intersection volumes and the original failing case. Inspect the current run under ~/.domino/p4. Correct the cause, save, reopen, then replay. Never count missing, filtered or suppressed geometry as clearance. Recheck external dependencies outside the hashed inputs manually.

For complete builds follow the chassis steps and [DSI conversion](../../mechanical/p4-dsi-cassette.md) in isolation before promotion. The outer shell alone predates the DSI conversion. Check every new lead for exact termination and stiffener length, available developed length after insertion, unloaded reserve, minimum radius, torsion, strain relief, extraction, swept clearance and endpoint seating. The DSI check samples 9 ribbon states against 17 power states and replays the rejected route. Check the supplied 200 mm ribbon with slack. Sampled CAD reserve alone cannot establish stress or supplier limits. The touch check uses the archived HDMI variant.

## 4. Inspect the saved revision

Use `python3 -B tools/p4.py view pcb --status` before opening an editor. Use view pcb for KiCad, view pcb3d for a managed FreeCAD STEP preview, or view cad for the assembly. Invoke again after each meaningful saved batch. Use view pcb3d --export-only to avoid opening windows. Respect editor locks, edits and ambiguous ownership. Never kill unrelated processes. Confirm the visible file, orientation and components after refresh.

## 5. Qualify against the actual revision

Run `python3 -B tools/p4.py review --json` for component IDs and revision digests. In the register, key evidence by that ID. Supply numeric level, current revision digest, repository-relative source, sha256, reviewer, result (pass for credit), uncertainty and next check. Link product-owned evidence only. Keep private logs outside the checkout. Q0 denotes estimate or absent qualifying evidence, Q1 drawing, Q2 verified geometry, Q3 mated fit and Q4 physical test. Changed sources or failed results require review. Confirm the evidence actually proves each assigned level. Never infer production readiness from a count or clean routing.

Run the workflow regression suite with `python3 -B -m unittest discover -s tests -p 'test_p4_*.py'`.

### Cable records

The global review scans named shape candidates in Document.xml. A candidate can be one conductor or a segment. Inspect the actual assembly for omitted or differently named leads. Group segments in one cable_routes entry per complete route. Supply objects (array of exact object names), assembly_sha256, supplier and measurements (each with source and sha256). Enter stock_mm, insert_a_mm, insert_b_mm, stiffener_a_mm, stiffener_b_mm, straight_a_mm, straight_b_mm, required_free_mm, reserve_mm, supplier_radius_mm and inside_radius_mm. Use free straight lengths from socket mouths and stiffener lengths from tips. Required free length spans the worst pose excluding the requested positive reserve and insertion depths. Record seating, strain_relief, torsion, clearance, service and motion with pass only for verified results. Missing values keep the route open. Reconcile these recorded measurements with native geometry and supplier drawings before acceptance.
