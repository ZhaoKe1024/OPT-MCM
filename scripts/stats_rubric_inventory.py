"""Inventory statistics for rubric runs (runs-国赛 / runs-研赛).

Counts per problem:
  - branches (output_* dirs)
  - refined rubrics (max round with evaluation/refined_rubric.json) and their criteria
  - aggregated rubric criteria
  - families (sum / or_group) from aggregated_refined_rubric_mapping.json
  - evaluation dimensions: distinct dimension slots across the pre-refinement
    direction rubrics (problem_analysis_prompts/<problem>/solution_directions/rubrics/*.json)

Usage:
  python scripts/stats_rubric_inventory.py [repo_root] [--json out.json] [--md out.md]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
from collections import OrderedDict


def max_round_refined(branch_dir: str):
    """Return (round_index, path) for the highest round that has a refined rubric."""
    rounds = []
    for d in glob.glob(os.path.join(branch_dir, "claude_automation", "round_*")):
        m = re.search(r"round_(\d+)$", d)
        if not m:
            continue
        p = os.path.join(d, "evaluation", "refined_rubric.json")
        if os.path.isfile(p):
            rounds.append((int(m.group(1)), p))
    if not rounds:
        return None
    return max(rounds, key=lambda x: x[0])


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def counts_for_problem(repo: str, run: str, problem: str):
    root = os.path.join(repo, run, "results", problem)
    out = OrderedDict()
    out["run"] = run
    out["problem"] = problem

    branches = sorted(
        d for d in glob.glob(os.path.join(root, "output_*")) if os.path.isdir(d)
    )
    out["branches"] = len(branches)
    out["branch_names"] = [os.path.basename(b) for b in branches]

    refined = []
    for b in branches:
        r = max_round_refined(b)
        if r:
            refined.append((os.path.basename(b), r[0], r[1]))
    out["refined_rubrics"] = len(refined)
    out["refined_criteria"] = 0
    out["refined_rounds"] = []
    for bname, ridx, p in refined:
        d = load_json(p)
        n = len(d.get("criteria", [])) if isinstance(d, dict) else len(d)
        out["refined_criteria"] += n
        out["refined_rounds"].append((bname, ridx, n))
    out["branches_without_rubric"] = [
        os.path.basename(b)
        for b in branches
        if os.path.basename(b) not in {x[0] for x in refined}
    ]

    agg_path = os.path.join(root, "aggregated_refined_rubric.json")
    map_path = os.path.join(root, "aggregated_refined_rubric_mapping.json")
    out["has_aggregated"] = os.path.isfile(agg_path) and os.path.isfile(map_path)
    out["aggregated_criteria"] = None
    out["families"] = None
    out["families_sum"] = None
    out["families_or_group"] = None
    out["family_titles"] = []
    if out["has_aggregated"]:
        agg = load_json(agg_path)
        out["aggregated_criteria"] = len(agg) if isinstance(agg, list) else len(agg.get("criteria", []))
        mp = load_json(map_path)
        fams = mp.get("families") or []
        out["families"] = len(fams)
        out["families_sum"] = sum(1 for f in fams if f.get("family_type") == "sum")
        out["families_or_group"] = sum(1 for f in fams if f.get("family_type") == "or_group")
        out["family_titles"] = [
            (f.get("family_id"), f.get("family_type"), f.get("title")) for f in fams
        ]

    # evaluation dimensions from pre-refinement direction rubrics
    rdir = os.path.join(repo, run, "problem_analysis_prompts", problem,
                        "solution_directions", "rubrics")
    dfiles = sorted(
        f for f in glob.glob(os.path.join(rdir, "*.json"))
        if os.path.isfile(f)
    )
    out["direction_rubrics"] = len(dfiles)
    slots = set()
    dim_instances = 0
    per_rubric = []
    for f in dfiles:
        d = load_json(f)
        dims = d.get("dimensions") or []
        per_rubric.append((os.path.basename(f), len(dims),
                           [x.get("dimension_id") for x in dims],
                           sum(len(x.get("criteria") or []) for x in dims)))
        dim_instances += len(dims)
        for k in range(1, len(dims) + 1):
            slots.add(k)
    out["dimension_instances"] = dim_instances
    out["dimension_slots"] = len(slots)
    out["dimensions"] = len(slots) if dfiles else None
    out["per_direction"] = per_rubric
    return out


def collect(repo: str):
    rows = []
    for run in ("runs-国赛", "runs-研赛"):
        rdir = os.path.join(repo, run, "results")
        if not os.path.isdir(rdir):
            continue
        for p in sorted(os.listdir(rdir)):
            if os.path.isdir(os.path.join(rdir, p)):
                rows.append(counts_for_problem(repo, run, p))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", default=".")
    ap.add_argument("--json", default=None)
    ap.add_argument("--md", default=None)
    args = ap.parse_args()
    rows = collect(os.path.abspath(args.repo))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)
    print(f"problems: {len(rows)}")
    for r in rows:
        print(f"{r['run']:8s} {r['problem']:12s} br={r['branches']:2d} "
              f"ref={r['refined_rubrics']:2d}/{r['branches']:2d} crit={r['refined_criteria']:3d} "
              f"agg={r['aggregated_criteria']} fam={r['families']}"
              f"({r['families_sum']}s/{r['families_or_group']}o) dim={r['dimensions']}")


if __name__ == "__main__":
    main()
