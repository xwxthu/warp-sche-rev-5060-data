#!/usr/bin/env python3
"""Reconstruct RTX5060 warp scheduler evidence from archived timeline CSV files."""

from __future__ import annotations

import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "analysis-2026-06-07-rtx5060-warp-scheduler" / "derived"
TIMELINE_ROOT = ROOT / "results" / "timeline_csv"
SUMMARY_ROOT = ROOT / "results" / "summaries" / "canonical"


def median(values):
    values = list(values)
    if not values:
        return ""
    return statistics.median(values)


def p95(values):
    values = sorted(values)
    if not values:
        return ""
    idx = int(round(0.95 * (len(values) - 1)))
    return values[idx]


def parse_field(variant: str) -> int | None:
    for token, value in [
        ("field17", 17),
        ("field12", 12),
        ("field08", 8),
        ("field8", 8),
        ("field04", 4),
        ("field4", 4),
        ("field01", 1),
        ("field1", 1),
    ]:
        if token in variant:
            return value
    return None


def classify_source(path: Path) -> str:
    parts = path.parts
    if "worker-129-paper-method-reproduction" in parts:
        return "W129"
    if "worker-141-same-method-discriminator-execution" in parts:
        return "W141"
    if "worker-142-same-method-controls-execution" in parts:
        return "W142"
    return "unknown"


def classify_family(variant: str) -> str:
    if variant.startswith("smdc03"):
        return "single_warp_window"
    if variant.startswith("smdc04"):
        return "matched_ready_field_sweep"
    if "rotate_g" in variant:
        return "shifted_mod4_active_set"
    if "mask_" in variant:
        return "explicit_mask"
    if "token_" in variant:
        return "token_control"
    if "warm_repeat" in variant or "prewarm8" in variant or "pad_group" in variant:
        return "frontend_layout_control"
    if "twofill" in variant:
        return "two_filler_measurement"
    if "long256" in variant:
        return "long_run"
    if variant.startswith("case_") or variant.startswith("base_") or variant.startswith("nop_"):
        return "paper_method_reproduction"
    return "other"


def active_warps_from_rows(rows):
    seen = sorted({int(row["warp"]) for row in rows})
    return "/".join(str(w) for w in seen)


def event_label(event):
    return f"W{event['warp']}:I{int(event['sample']):02d}"


def trial_events(rows):
    return sorted(
        rows,
        key=lambda row: (
            int(row["delta_from_trial_min"]),
            int(row["clock"]),
            int(row["warp"]),
            int(row["sample"]),
        ),
    )


def burst_stats(events):
    max_burst_by_warp = defaultdict(int)
    cur_warp = None
    cur_len = 0
    for event in events:
        warp = int(event["warp"])
        if warp == cur_warp:
            cur_len += 1
        else:
            if cur_warp is not None:
                max_burst_by_warp[cur_warp] = max(max_burst_by_warp[cur_warp], cur_len)
            cur_warp = warp
            cur_len = 1
    if cur_warp is not None:
        max_burst_by_warp[cur_warp] = max(max_burst_by_warp[cur_warp], cur_len)
    return max_burst_by_warp


def analyze_file(path: Path):
    with path.open(newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        return None, []

    variant = rows[0]["variant"]
    by_trial = defaultdict(list)
    for row in rows:
        by_trial[int(row["trial"])].append(row)

    first_warp_counts = Counter()
    first4_counts = Counter()
    first8_counts = Counter()
    same_i01_ranks = []
    same_i01_deltas = []
    other_i00_before = []
    spans = []
    max_gaps = []
    first_trial_events = []
    per_trial_rows = []
    service_counts = Counter()
    max_burst_by_warp = Counter()
    max_rank_gap_by_warp = defaultdict(int)
    last_rank_by_warp = {}
    max_cycle_gap_by_warp = defaultdict(int)
    last_cycle_by_warp = {}

    for trial, trial_rows in sorted(by_trial.items()):
        events = trial_events(trial_rows)
        if trial == min(by_trial):
            first_trial_events = [
                {
                    "rank": rank,
                    "event": event_label(event),
                    "warp": int(event["warp"]),
                    "sample": int(event["sample"]),
                    "delta": int(event["delta_from_trial_min"]),
                    "clock": int(event["clock"]),
                }
                for rank, event in enumerate(events[:24])
            ]

        first_event = events[0]
        first_warp = int(first_event["warp"])
        first_warp_counts[first_warp] += 1
        first4 = " ".join(event_label(event) for event in events[:4])
        first8 = " ".join(event_label(event) for event in events[:8])
        first4_counts[first4] += 1
        first8_counts[first8] += 1

        first_i01_rank = None
        first_i01_delta = None
        for rank, event in enumerate(events):
            warp = int(event["warp"])
            sample = int(event["sample"])
            service_counts[warp] += 1
            if warp in last_rank_by_warp:
                max_rank_gap_by_warp[warp] = max(max_rank_gap_by_warp[warp], rank - last_rank_by_warp[warp])
            last_rank_by_warp[warp] = rank
            cycle = int(event["delta_from_trial_min"])
            if warp in last_cycle_by_warp:
                max_cycle_gap_by_warp[warp] = max(max_cycle_gap_by_warp[warp], cycle - last_cycle_by_warp[warp])
            last_cycle_by_warp[warp] = cycle
            if warp == first_warp and sample == 1 and first_i01_rank is None:
                first_i01_rank = rank
                first_i01_delta = cycle

        if first_i01_rank is not None:
            same_i01_ranks.append(first_i01_rank)
            same_i01_deltas.append(first_i01_delta)
            other_i00_before.append(
                sum(
                    1
                    for event in events[:first_i01_rank]
                    if int(event["warp"]) != first_warp and int(event["sample"]) == 0
                )
            )

        deltas = [int(event["delta_from_trial_min"]) for event in events]
        spans.append(max(deltas) - min(deltas))
        gaps = [b - a for a, b in zip(deltas, deltas[1:])]
        max_gaps.append(max(gaps) if gaps else 0)

        trial_bursts = burst_stats(events)
        for warp, length in trial_bursts.items():
            max_burst_by_warp[warp] = max(max_burst_by_warp[warp], length)

        per_trial_rows.append(
            {
                "variant": variant,
                "trial": trial,
                "first_event": event_label(first_event),
                "first_warp": first_warp,
                "first4": first4,
                "first8": first8,
                "same_first_warp_i01_rank0": first_i01_rank if first_i01_rank is not None else "",
                "same_first_warp_i01_rank1": first_i01_rank + 1 if first_i01_rank is not None else "",
                "first_warp_i00_to_i01_clock_cycles": first_i01_delta if first_i01_delta is not None else "",
                "other_i00_before_same_i01": other_i00_before[-1] if first_i01_rank is not None else "",
                "trial_clock_span_cycles": spans[-1],
                "max_adjacent_event_gap_cycles": max_gaps[-1],
            }
        )

    dominant_first4, dominant_first4_count = first4_counts.most_common(1)[0]
    dominant_first8, dominant_first8_count = first8_counts.most_common(1)[0]
    total_events = sum(service_counts.values())
    active_warps = active_warps_from_rows(rows)
    summary = {
        "worker": classify_source(path),
        "family": classify_family(variant),
        "variant": variant,
        "field": parse_field(variant),
        "timeline_csv": str(path.relative_to(ROOT)),
        "trials": len(by_trial),
        "active_warps": active_warps,
        "data_rows": len(rows),
        "first_warp_counts": dict(sorted(first_warp_counts.items())),
        "dominant_first4": dominant_first4,
        "dominant_first4_count": dominant_first4_count,
        "dominant_first8": dominant_first8,
        "dominant_first8_count": dominant_first8_count,
        "median_rank_same_first_warp_i01_rank0": median(same_i01_ranks),
        "median_rank_same_first_warp_i01_rank1": median([x + 1 for x in same_i01_ranks]),
        "median_first_warp_i00_to_i01_clock_cycles": median(same_i01_deltas),
        "median_other_i00_before_same_i01": median(other_i00_before),
        "other_i00_before_same_i01_counts": dict(sorted(Counter(other_i00_before).items())),
        "median_trial_clock_span_cycles": median(spans),
        "median_max_adjacent_event_gap_cycles": median(max_gaps),
        "p95_max_adjacent_event_gap_cycles": p95(max_gaps),
        "service_counts": dict(sorted(service_counts.items())),
        "service_shares": {
            warp: round(count / total_events, 6)
            for warp, count in sorted(service_counts.items())
        },
        "max_burst_by_warp": dict(sorted(max_burst_by_warp.items())),
        "max_rank_gap_by_warp": dict(sorted(max_rank_gap_by_warp.items())),
        "max_cycle_gap_by_warp": dict(sorted(max_cycle_gap_by_warp.items())),
        "first_trial_events": first_trial_events,
    }
    return summary, per_trial_rows


def write_csv(path: Path, rows, fieldnames):
    with path.open("w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def raw_line_lookup(path: Path):
    lookup = {}
    with path.open(newline="") as fh:
        reader = csv.DictReader(fh)
        for line_number, row in enumerate(reader, start=2):
            key = (
                int(row["trial"]),
                int(row["warp"]),
                int(row["sample"]),
                int(row["clock"]),
                int(row["delta_from_trial_min"]),
            )
            lookup[key] = (line_number, row)
    return lookup


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    summaries = []
    per_trial = []
    for path in sorted(TIMELINE_ROOT.glob("**/*_timeline.csv")):
        summary, trial_rows = analyze_file(path)
        if summary is None:
            continue
        summaries.append(summary)
        per_trial.extend(trial_rows)

    with (OUT_DIR / "timeline_policy_summary.json").open("w") as fh:
        json.dump(summaries, fh, indent=2, sort_keys=True)

    summary_csv_rows = []
    for item in summaries:
        row = dict(item)
        for key in [
            "first_warp_counts",
            "other_i00_before_same_i01_counts",
            "service_counts",
            "service_shares",
            "max_burst_by_warp",
            "max_rank_gap_by_warp",
            "max_cycle_gap_by_warp",
            "first_trial_events",
        ]:
            row[key] = json.dumps(row[key], sort_keys=True)
        summary_csv_rows.append(row)
    write_csv(
        OUT_DIR / "timeline_policy_summary.csv",
        summary_csv_rows,
        [
            "worker",
            "family",
            "variant",
            "field",
            "timeline_csv",
            "trials",
            "active_warps",
            "data_rows",
            "first_warp_counts",
            "dominant_first4",
            "dominant_first4_count",
            "dominant_first8",
            "dominant_first8_count",
            "median_rank_same_first_warp_i01_rank0",
            "median_rank_same_first_warp_i01_rank1",
            "median_first_warp_i00_to_i01_clock_cycles",
            "median_other_i00_before_same_i01",
            "other_i00_before_same_i01_counts",
            "median_trial_clock_span_cycles",
            "median_max_adjacent_event_gap_cycles",
            "p95_max_adjacent_event_gap_cycles",
            "service_counts",
            "service_shares",
            "max_burst_by_warp",
            "max_rank_gap_by_warp",
            "max_cycle_gap_by_warp",
            "first_trial_events",
        ],
    )

    write_csv(
        OUT_DIR / "timeline_per_trial.csv",
        per_trial,
        [
            "variant",
            "trial",
            "first_event",
            "first_warp",
            "first4",
            "first8",
            "same_first_warp_i01_rank0",
            "same_first_warp_i01_rank1",
            "first_warp_i00_to_i01_clock_cycles",
            "other_i00_before_same_i01",
            "trial_clock_span_cycles",
            "max_adjacent_event_gap_cycles",
        ],
    )

    evidence = []
    for item in summaries:
        variant = item["variant"]
        if item["family"] in {
            "paper_method_reproduction",
            "matched_ready_field_sweep",
            "shifted_mod4_active_set",
            "explicit_mask",
            "token_control",
            "frontend_layout_control",
            "two_filler_measurement",
            "long_run",
        }:
            evidence.append(
                {
                    "variant": variant,
                    "family": item["family"],
                    "active_warps": item["active_warps"],
                    "field": item["field"],
                    "first_warp_counts": item["first_warp_counts"],
                    "dominant_first4": item["dominant_first4"],
                    "dominant_first8": item["dominant_first8"],
                    "same_i01_rank1": item["median_rank_same_first_warp_i01_rank1"],
                    "other_i00_before_same_i01": item["median_other_i00_before_same_i01"],
                    "median_first_warp_i00_to_i01_clock_cycles": item["median_first_warp_i00_to_i01_clock_cycles"],
                    "median_trial_clock_span_cycles": item["median_trial_clock_span_cycles"],
                    "median_max_adjacent_event_gap_cycles": item["median_max_adjacent_event_gap_cycles"],
                    "service_shares": item["service_shares"],
                    "max_burst_by_warp": item["max_burst_by_warp"],
                }
            )
    with (OUT_DIR / "policy_evidence_compact.json").open("w") as fh:
        json.dump(evidence, fh, indent=2, sort_keys=True)

    key_variants = {
        "base_compiler_controls",
        "case_a_clock_zero_controls",
        "case_b_second_wait4",
        "case_c_second_field17_no_yield_control",
        "case_c_second_field1_yield_candidate",
        "smdc04__g0_matched__field17",
        "smdc04__g0_matched__field01",
        "smdc04__g0_matched__field04",
        "smdc04__g0_matched__field08",
        "smdc05_rotate_g0_field01",
        "smdc05_rotate_g1_field01",
        "smdc05_rotate_g2_field01",
        "smdc05_rotate_g3_field01",
        "smdc08_long256_field01",
    }
    first_trial_rows = []
    for item in summaries:
        if item["variant"] not in key_variants:
            continue
        for event in item["first_trial_events"][:16]:
            first_trial_rows.append(
                {
                    "variant": item["variant"],
                    "active_warps": item["active_warps"],
                    "field": item["field"],
                    "rank": event["rank"],
                    "event": event["event"],
                    "warp": event["warp"],
                    "sample": event["sample"],
                    "delta": event["delta"],
                    "clock": event["clock"],
                }
            )
    write_csv(
        OUT_DIR / "key_first_trial_events.csv",
        first_trial_rows,
        ["variant", "active_warps", "field", "rank", "event", "warp", "sample", "delta", "clock"],
    )

    raw_reference_rows = []
    for item in summaries:
        if item["variant"] not in key_variants:
            continue
        path = ROOT / item["timeline_csv"]
        lookup = raw_line_lookup(path)
        for event in item["first_trial_events"][:12]:
            key = (0, event["warp"], event["sample"], event["clock"], event["delta"])
            found = lookup.get(key)
            if not found:
                continue
            line_number, row = found
            raw_reference_rows.append(
                {
                    "variant": item["variant"],
                    "timeline_csv": item["timeline_csv"],
                    "line_number": line_number,
                    "rank_in_reconstructed_trial0": event["rank"],
                    "event": event["event"],
                    "trial": row["trial"],
                    "active_warps": row.get("active_warps", ""),
                    "warp": row["warp"],
                    "sample": row["sample"],
                    "clock": row["clock"],
                    "delta_from_trial_min": row["delta_from_trial_min"],
                }
            )
    write_csv(
        OUT_DIR / "key_raw_csv_rows.csv",
        raw_reference_rows,
        [
            "variant",
            "timeline_csv",
            "line_number",
            "rank_in_reconstructed_trial0",
            "event",
            "trial",
            "active_warps",
            "warp",
            "sample",
            "clock",
            "delta_from_trial_min",
        ],
    )

    focused_rows = []
    for item in summaries:
        if item["variant"] in key_variants or item["family"] in {
            "single_warp_window",
            "shifted_mod4_active_set",
            "explicit_mask",
            "frontend_layout_control",
            "two_filler_measurement",
            "long_run",
        }:
            focused_rows.append(
                {
                    "variant": item["variant"],
                    "family": item["family"],
                    "active_warps": item["active_warps"],
                    "field": item["field"],
                    "trials": item["trials"],
                    "first_warp_counts": json.dumps(item["first_warp_counts"], sort_keys=True),
                    "dominant_first4": item["dominant_first4"],
                    "dominant_first8": item["dominant_first8"],
                    "same_i01_rank1": item["median_rank_same_first_warp_i01_rank1"],
                    "other_i00_before_same_i01": item["median_other_i00_before_same_i01"],
                    "median_first_warp_i00_to_i01_clock_cycles": item["median_first_warp_i00_to_i01_clock_cycles"],
                    "median_trial_clock_span_cycles": item["median_trial_clock_span_cycles"],
                    "median_max_adjacent_event_gap_cycles": item["median_max_adjacent_event_gap_cycles"],
                    "service_shares": json.dumps(item["service_shares"], sort_keys=True),
                    "max_burst_by_warp": json.dumps(item["max_burst_by_warp"], sort_keys=True),
                }
            )
    write_csv(
        OUT_DIR / "focused_policy_evidence.csv",
        focused_rows,
        [
            "variant",
            "family",
            "active_warps",
            "field",
            "trials",
            "first_warp_counts",
            "dominant_first4",
            "dominant_first8",
            "same_i01_rank1",
            "other_i00_before_same_i01",
            "median_first_warp_i00_to_i01_clock_cycles",
            "median_trial_clock_span_cycles",
            "median_max_adjacent_event_gap_cycles",
            "service_shares",
            "max_burst_by_warp",
        ],
    )

    candidate_rows = [
        {
            "candidate": "Strict oldest fallback (GTO-like)",
            "expected_signature": "When W12 becomes ineligible, next ready warp among 0/4/8 would be W0",
            "observed_counterexample": "field1/field4 matched-ready first3 are W12:I00 W8:I00 W4:I00; field8 first4 is W12:I00 W8:I00 W4:I00 W0:I00",
            "assessment": "Rejected for group-mode matched-ready data",
        },
        {
            "candidate": "Round-robin fallback",
            "expected_signature": "Fallback should follow a rotating pointer independent of highest ready warp and should not consistently choose descending 12->8->4 across 64 trials and shifted mod4 sets",
            "observed_counterexample": "shifted mod4 sets start at highest warp in each set: 12,13,14,15 for g0..g3; fallback first4 descends to the next lower active warp",
            "assessment": "Not supported by stable group-mode signatures",
        },
        {
            "candidate": "Always youngest, non-greedy",
            "expected_signature": "Highest active warp would keep winning whenever ready, preventing long same-warp bursts after I01",
            "observed_counterexample": "After W12:I01, traces show W12:I02..I06 and max_burst_by_warp=31 while all warps get equal service by kernel end",
            "assessment": "Rejected; policy is greedy first, youngest only on fallback",
        },
        {
            "candidate": "Compiler Guided Greedy Then Youngest",
            "expected_signature": "Control bits set eligibility; scheduler keeps same warp when eligible; if not eligible, choose youngest ready warp",
            "observed_counterexample": "Supported by field17 greedy return after one other I00, field1/4 return after two other I00, field8 return after three other I00, and shifted active-set highest-warp starts",
            "assessment": "Best fit",
        },
    ]
    write_csv(
        OUT_DIR / "candidate_policy_matrix.csv",
        candidate_rows,
        ["candidate", "expected_signature", "observed_counterexample", "assessment"],
    )

    print(f"Wrote {len(summaries)} timeline summaries to {OUT_DIR}")


if __name__ == "__main__":
    main()
