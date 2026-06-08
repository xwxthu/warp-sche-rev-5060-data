# Plan And Log

## Goal

Analyze the archived RTX5060/SM120 Figure-4-style warp scheduling experiments, following the reasoning style of the MICRO25 NVIDIA reverse-engineering paper, and produce a Markdown report that identifies the most likely hardware issue scheduler policy.

## Working Rules

- Treat archived experiment files as immutable inputs.
- Recompute key statistics from raw timeline CSV instead of relying only on existing summaries.
- Separate direct observations from inferred scheduler policy.
- Preserve the known limitation: CLOCK timelines are reconstructed from lane-0 `SR_CLOCKLO`, not direct per-cycle issue traces.

## Analysis Questions

1. Do the timeline events support greedy same-warp issue when the last-issued warp remains eligible?
2. When the greedy warp is made temporarily ineligible by control bits, does fallback select youngest, oldest, or round-robin among ready warps?
3. Do active-set, mask, frontend/layout, and reconstruction controls preserve the same signature?
4. Does the long-run data refute the "Youngest causes severe progress imbalance" concern, or does service eventually equalize?
5. What exact policy statement best fits all observations without overclaiming beyond the data?

## Status Log

- 2026-06-07: Created fresh analysis workspace.
- 2026-06-07: Read repository README, methods, results README, experiment index, canonical summaries, and MICRO25 paper sections around CGGTY/Figure 4.
- 2026-06-07: Implemented `scripts/analyze_timelines.py` to reconstruct per-trial CLOCK event order from raw timeline CSV files.
- 2026-06-07: Generated derived evidence tables in `derived/`, including focused policy evidence, raw CSV row references, and candidate policy matrix.
- 2026-06-07: Wrote final Markdown report in `report/rtx5060-warp-scheduler-analysis.md`.
- 2026-06-07: Verified the analysis script can rerun and checked report links.

## Outcome

The archived RTX5060/SM120 data best supports Compiler Guided Greedy Then Youngest (CGGTY). The same-method NoYield/Stall control sweep supports greedy same-warp issue after eligibility returns, and youngest fallback while the previous warp is temporarily ineligible. The long-run sidecar shows equal final service share, so the youngest component appears to create short-term phase skew rather than aggregate starvation in this finite-stream experiment.
