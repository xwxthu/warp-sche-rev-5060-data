# RTX5060 Warp Scheduler Analysis Workspace

Created: 2026-06-07

This directory is a fresh analysis workspace for deriving the most likely RTX5060/SM120 warp issue scheduler policy from the archived experiment data.

Inputs are read-only:

- `../micro25-nv-paper/paper.md`
- `../README.zh.md`
- `../methods/methods.zh.md`
- `../results/results-readme.zh.md`
- `../results/experiment_index.csv`
- `../results/timeline_csv/**/*.csv`
- `../results/summaries/canonical/**/*.csv`
- `../results/run_logs/*.run.txt`
- `../results/patch_reports/*.patch.json`
- `../sass/**/*.txt`

Workspace layout:

- `docs/plan.md`: working plan and analysis log.
- `scripts/analyze_timelines.py`: reproducible timeline reconstruction and policy evidence extraction.
- `derived/`: generated CSV/JSON evidence tables.
- `report/rtx5060-warp-scheduler-analysis.md`: final Markdown report.

