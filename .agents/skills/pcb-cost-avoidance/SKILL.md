---
name: pcb-cost-avoidance
description: Use on every new PCB, board revision, circuit design, BOM review, part substitution and JLCPCB manufacturing estimate. Compare complete assembly cost and availability before choosing footprints and after routing.
---

# PCB cost avoidance

Apply project requirements first. Preserve function, electrical margins, protection, firmware compatibility, reliability and fit. A cost target never authorizes a purchase, a reduction in protection or publication of private inventory.

## Before choosing parts

1. Recall relevant project decisions in Agentmemory when available. Search the owner's parts warehouse first by function, specifications and aliases. Use parts_find or the parts CLI. Honor inventory warnings, location and unverified order counts. Separate on-hand cash savings from replacement cost. If access is unavailable, identify the missing evidence.
2. Reconsider each function across vendors, including Chinese manufacturers. Compare packages, footprints, integrated and discrete solutions. Reuse values and part numbers where electrically sound. Remove redundant functions only if requirements still hold.
3. Investigate at least three alternatives for each part over US$1, each fee-bearing Extended part, each assembly tier driver and each stock shortage. Include headers, mating plugs and through-hole hardware. If fewer are viable, identify what was checked and why it failed.
4. Check exact manufacturer, full MPN and JLCPCB/LCSC code against manufacturer data. Verify pin numbering, package, pads, height, clearance, ratings, derating, heat, fault limits, startup and firmware behavior. Flag contradictions and identify required rerouting or tests. Resolve shortages before freezing the design or explicitly flag the blocker.

## Compare the same batches

Use dated prices and stock, links, per-board quantities and required quantities including spares, minimums and attrition. Prefer Basic and Preferred where sound. For 2, 3, 5 and 10 assembled boards and any requested quantities, compare Economic, Standard and selective hand assembly with the actual fee rules for each tier. Mark infeasible combinations. Count bare-board minimums, setup, stencil, feeders, soldering, inspection, loose parts and mating plugs. Count each charge once. Separate one-time and recurring expenses, batch and per-board totals, estimates and live quotes. State exclusions and unconfirmed assumptions.

Rank substitutions by total batch savings. A cheaper unit can lose after a feeder charge. Show tradeoffs and any affected qualification. Record an independent availability and cost review before routing and repeat it on the routed BOM. Challenge expensive functions and fee drivers both times. Recheck affected circuits and layout after substitutions. Report missing checks honestly.
