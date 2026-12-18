"""Render the rubric inventory markdown from stats_rubric_inventory.json."""
from __future__ import annotations

import json
import sys
from collections import Counter


def fmt(v):
    return "—" if v is None else str(v)


def table(rows, run):
    out = []
    out.append("| 题目 | 分支数 | 有最终轮 rubric 的分支 | 精炼 criteria 合计 | 聚合 criteria | family 总数 | sum | or_group | 维度 |")
    out.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for r in rows:
        if r["run"] != run:
            continue
        out.append(
            f"| {r['problem']} | {r['branches']} | {r['refined_rubrics']}/{r['branches']} | "
            f"{r['refined_criteria']} | {fmt(r['aggregated_criteria'])} | {fmt(r['families'])} | "
            f"{fmt(r['families_sum'])} | {fmt(r['families_or_group'])} | {fmt(r['dimensions'])} |"
        )
    return "\n".join(out)


def agg(rows, run):
    rs = [r for r in rows if r["run"] == run]
    keys = ["branches", "refined_rubrics", "refined_criteria", "aggregated_criteria",
            "families", "families_sum", "families_or_group"]
    tot = {k: sum(r[k] for r in rs if r[k] is not None) for k in keys}
    mean = {k: tot[k] / len(rs) for k in keys}
    return rs, tot, mean


def main():
    src, dst = sys.argv[1], sys.argv[2]
    rows = json.load(open(src, encoding="utf-8"))
    g, _, m = agg(rows, "runs-国赛")
    y, _, my = agg(rows, "runs-研赛")
    all_rows = rows

    L = []
    L.append("# 评估细则库统计（runs-国赛 / runs-研赛）")
    L.append("")
    L.append("统计对象：`runs-国赛/results/<题目>/output_*/claude_automation/round_<max>/refined_rubric.json` "
             "以及 `runs-研赛` 对应目录；配套的题级聚合文件 `aggregated_refined_rubric.json` / "
             "`aggregated_refined_rubric_mapping.json`。")
    L.append("")
    L.append("> 实测路径比原描述多一层 `evaluation/`："
             "`output_*/claude_automation/round_XX/evaluation/refined_rubric.json`。"
             "`<max>` 取该分支中**实际存在 refined_rubric.json 的最大轮次**（已核对：不存在"
             "“最大轮次缺文件、更早轮次有文件”的情况）。")
    L.append("")
    L.append("## 统计口径")
    L.append("")
    L.append("| 指标 | 定义 |")
    L.append("| --- | --- |")
    L.append("| family | 题级 `aggregated_refined_rubric_mapping.json` 中 `families` 的条数；`sum` 为可加和家族，`or_group` 为互斥路线家族 |")
    L.append("| 维度 | 精炼前每个方向 rubric（`problem_analysis_prompts/<题目>/solution_directions/rubrics/*.json` 的 `dimensions`）去重后的维度槽位数；4 维骨架为 建模设定 / 求解正确性 / 验证 / 输出合规 |")
    L.append("| criteria | 分两列：**精炼 criteria** = 所有 `output_*` 最终轮 refined_rubric.json 的 criteria 条数之和；**聚合 criteria** = 题级 `aggregated_refined_rubric.json` 的 criteria 条数 |")
    L.append("")
    L.append("说明：refined_rubric.json 本身是扁平 criteria 列表，不含 family / dimension 字段；"
             "family 只存在于题级聚合 mapping，维度只存在于精炼前的方向 rubric，因此三者来自不同层的文件。")
    L.append("")
    L.append("## 总体汇总")
    L.append("")
    L.append("| 指标 | 国赛（%d 题） | 研赛（%d 题） | 合计 |" % (len(g), len(y)))
    L.append("| --- | ---: | ---: | ---: |")

    totals = {}
    for r in all_rows:
        for k in ["branches", "refined_rubrics", "refined_criteria", "aggregated_criteria",
                  "families", "families_sum", "families_or_group"]:
            if r.get(k) is not None:
                totals[k] = totals.get(k, 0) + r[k]

    def avg(k):
        n = len(all_rows)
        return totals[k] / n

    def row(label, k):
        L.append(f"| {label} | {m[k]:.2f} | {my[k]:.2f} | {totals[k]} |")

    row("分支数（output_*）均值 / 总量", "branches")
    row("有最终轮 rubric 的分支数均值 / 总量", "refined_rubrics")
    row("精炼 criteria 均值 / 总量", "refined_criteria")
    row("聚合 criteria 均值 / 总量", "aggregated_criteria")
    row("family 总数均值 / 总量", "families")
    row("其中 sum family 均值 / 总量", "families_sum")
    row("其中 or_group family 均值 / 总量", "families_or_group")

    def dimstat(rs):
        c = Counter(r["dimensions"] for r in rs)
        parts = [f"{k} 维×{c[k]} 题" for k in sorted(c, key=lambda x: (x is None, x))]
        return "、".join(parts)

    L.append(f"| 每题目维度分布 | {dimstat(g)} | {dimstat(y)} | — |")

    def fam_text(c):
        return "、".join(f"{k} family×{c[k]} 题" for k in sorted(c))

    fam_dist_g = Counter(r["families"] for r in g)
    fam_dist_y = Counter(r["families"] for r in y)
    L.append(f"| 每题目 family 数分布 | {fam_text(fam_dist_g)} | {fam_text(fam_dist_y)} | — |")

    miss = [r for r in all_rows if r["refined_rubrics"] < r["branches"]]
    L.append("")
    L.append(f"- 共 {len(all_rows)} 道题、{totals['branches']} 个解方向分支；其中 {totals['refined_rubrics']} 个分支"
             f"生成了最终轮 refined_rubric.json，{totals['branches'] - totals['refined_rubrics']} 个分支没有（迭代评估未跑或中断）。")
    L.append(f"- 聚合 rubric 共 {totals['aggregated_criteria']} 条 criteria，归并为 {totals['families']} 个 family"
             f"（sum {totals['families_sum']} + or_group {totals['families_or_group']}）。")
    L.append(f"- 精炼 rubric 平均每题 {totals['refined_criteria'] / len(all_rows):.1f} 条 criteria，"
             f"经聚合去重后平均每题 {totals['aggregated_criteria'] / len(all_rows):.1f} 条。")
    L.append("")
    L.append("## 国赛（22 题）")
    L.append("")
    L.append(table(rows, "runs-国赛"))
    L.append("")
    L.append("## 研赛（14 题）")
    L.append("")
    L.append(table(rows, "runs-研赛"))
    L.append("")
    L.append("## 数据缺口与注意事项")
    L.append("")
    L.append("以下题目的部分解方向分支**没有**最终轮 rubric（括号内为 有 rubric 分支数/总分支数）：")
    L.append("")
    for r in miss:
        names = "、".join(r.get("branches_without_rubric", [])) or ""
        L.append(f"- {r['run']} {r['problem']}（{r['refined_rubrics']}/{r['branches']}）：未出 rubric 的分支 {names}")
    L.append("")
    L.append("- 部分题目的聚合结果被压成 **1 个 or_group family**（高教社杯2017B、高教社杯2020C、高教社杯2024C、"
             "CPMCM2017C、CPMCM2017E），因此 family 计数为 1，但聚合 criteria 仍有 12–33 条。")
    L.append("- 高教社杯2025A 的聚合映射只纳入 2 个分支（其余分支未产出 refined_rubric.json），"
             "且该题方向 rubric 为 5 维骨架，因此维度列显示 5，属于 4 维骨架之外的个例。")
    L.append("- 高教社杯2025A 题根目录另有旧版 `refined_rubric.json` / `refined_rubric_mapping.json`（list 形式），"
             "本统计按 `aggregated_*` 文件口径，未使用旧版。")
    L.append("- 维度列是“方向 rubric 维度槽位去重数”，不是语义聚类结果；如需按 4 类语义（建模设定/求解正确性/验证/输出合规）"
             "重新归并，需要额外的规则或人工标注。")
    L.append("")
    L.append("---")
    L.append("")
    L.append("生成脚本：`scripts/stats_rubric_inventory.py`；中间数据：`stats_rubric_inventory.json`。")

    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("written", dst)


if __name__ == "__main__":
    main()
