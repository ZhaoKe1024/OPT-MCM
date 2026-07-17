from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rubric_workflow.schemas.config import AppConfig, LLMConfig
from rubric_workflow.services.env import load_app_config
from rubric_workflow.services.io import write_json
from rubric_workflow.services.llm_client import LLMClientError, OpenAICompatibleClient


SYSTEM_PROMPT = """You are a strict mathematical-modeling evaluator.

You will receive:
1. the original problem materials
2. a shared problem analysis
3. one aggregated rubric whose criteria were selected from multiple original rubrics
4. one solution report

Your job:
- for each criterion, first determine the evidence-based reason
- then assign the numeric score based on that reason
- give concise Chinese reasons grounded in the provided texts

Hard requirements:
- Score every criterion listed in the rubric.
- For each criterion, reason first and score second.
- Award each criterion a numeric score between 0 and its full_score.
- Reasons must be evidence-based, concise, and truthful.
- Do not invent formulas, experiments, or files not present in the context.
- Do not select routes and do not compute any final total score yourself. The program will aggregate scores later.
- Return only valid JSON.
"""


DEFAULT_SUPPORTED_TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".json",
    ".csv",
    ".yaml",
    ".yml",
    ".py",
}


def _read_text_file(path: Path) -> str:
    for encoding in ("utf-8", "utf-8-sig", "gb18030"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="ignore")


def _read_json(path: Path) -> Any:
    return json.loads(_read_text_file(path))


def _load_llm_config_from_provider(
    config_path: Path,
    provider: str,
    *,
    timeout: int,
    temperature: float,
    max_retries: int,
) -> AppConfig:
    payload = _read_json(config_path)
    if not isinstance(payload, dict):
        raise ValueError(f"LLM config root must be an object: {config_path}")
    provider_payload = payload.get(provider)
    if not isinstance(provider_payload, dict):
        raise KeyError(f"Provider '{provider}' not found in {config_path}")
    return AppConfig(
        llm=LLMConfig(
            base_url=str(provider_payload.get("base_url", "")),
            api_key=str(provider_payload.get("api_key", "")),
            model=str(provider_payload.get("model_name", provider_payload.get("model", ""))),
            timeout=timeout,
            temperature=temperature,
            max_retries=max_retries,
        )
    )


def _resolve_config(args: argparse.Namespace) -> AppConfig:
    if args.llm_config_json:
        return _load_llm_config_from_provider(
            Path(args.llm_config_json).resolve(),
            args.provider,
            timeout=args.timeout,
            temperature=args.temperature,
            max_retries=args.max_retries,
        )

    config = load_app_config(args.dotenv_path)
    config.llm.timeout = args.timeout
    config.llm.temperature = args.temperature
    config.llm.max_retries = args.max_retries
    if args.model:
        config.llm.model = args.model
    if args.base_url:
        config.llm.base_url = args.base_url
    if args.api_key:
        config.llm.api_key = args.api_key
    return config


def _normalize_rubric(raw: Any, rubric_path: Path) -> list[dict[str, Any]]:
    if isinstance(raw, list):
        entries = raw
    elif isinstance(raw, dict) and isinstance(raw.get("criteria"), list):
        entries = raw["criteria"]
    else:
        raise ValueError(f"Unsupported rubric format: {rubric_path}")

    normalized: list[dict[str, Any]] = []
    for item in entries:
        if not isinstance(item, dict):
            raise ValueError(f"Each rubric item must be an object: {rubric_path}")
        criterion_id = str(item.get("criterion_id", "")).strip()
        if not criterion_id:
            raise ValueError(f"Rubric item missing criterion_id: {rubric_path}")
        normalized.append(item)
    return normalized


def _normalize_source_rubric(raw: Any, rubric_path: Path) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    entries = _normalize_rubric(raw, rubric_path)
    index: dict[str, dict[str, Any]] = {}
    for item in entries:
        criterion_id = str(item["criterion_id"])
        if criterion_id in index:
            raise ValueError(f"Duplicate criterion_id in source rubric {rubric_path}: {criterion_id}")
        index[criterion_id] = item
    return entries, index


def _read_path_text(
    path: Path,
    *,
    label: str,
    supported_extensions: set[str] | None = None,
    max_files: int = 20,
    max_chars_per_file: int = 24000,
) -> str:
    supported = supported_extensions or DEFAULT_SUPPORTED_TEXT_EXTENSIONS
    path = path.resolve()
    if path.is_file():
        return _read_text_file(path)
    if not path.is_dir():
        raise FileNotFoundError(f"{label} does not exist: {path}")

    files = [
        item
        for item in sorted(path.rglob("*"))
        if item.is_file() and item.suffix.lower() in supported
    ]
    if not files:
        raise FileNotFoundError(
            f"{label} directory has no readable text files with supported suffixes: {sorted(supported)}"
        )

    chunks: list[str] = []
    for index, file_path in enumerate(files[:max_files], start=1):
        text = _read_text_file(file_path).strip()
        if not text:
            continue
        if len(text) > max_chars_per_file:
            text = text[:max_chars_per_file] + "\n...[truncated]"
        relative = file_path.relative_to(path)
        chunks.append(f"## File {index}: {relative.as_posix()}\n\n{text}")
    return "\n\n".join(chunks)


def _derive_problem_id(args: argparse.Namespace, rubric_path: Path) -> str:
    if args.problem_id:
        return str(args.problem_id)
    if rubric_path.parent.name:
        return rubric_path.parent.name
    return "unknown_problem"


def _default_output_dir(problem_id: str) -> Path:
    return ROOT / "runs" / "scores" / problem_id


def _default_output_stem(report_path: Path, problem_id: str) -> str:
    results_root = ROOT / "runs" / "results" / problem_id
    try:
        relative = report_path.resolve().relative_to(results_root.resolve())
        parts = list(relative.parts)
        if parts and parts[-1].lower().endswith((".md", ".txt")):
            parts[-1] = Path(parts[-1]).stem
        return "__".join(parts)
    except ValueError:
        return report_path.stem


def _default_mapping_path(rubric_path: Path) -> Path:
    if rubric_path.name.endswith(".json"):
        return rubric_path.with_name(rubric_path.stem + "_mapping.json")
    return rubric_path.with_name("aggregated_refined_rubric_mapping.json")


def _repair_source_rubric_path(raw_path: str, results_dir: Path) -> Path:
    path = Path(raw_path).resolve()
    if path.exists():
        return path

    parts = list(path.parts)
    # Try to find the output subdirectory marker, handling both
    # "output_direction_*" and "output_branch_*" naming conventions.
    direction_idx = next(
        (
            idx
            for idx, part in enumerate(parts)
            if part.startswith("output_direction_") or part.startswith("output_branch_")
        ),
        None,
    )
    if direction_idx is None:
        return path

    repaired = (results_dir / Path(*parts[direction_idx:])).resolve()
    if repaired.exists():
        return repaired

    # Second attempt: try looking for the path under the results_dir
    # without the shared prefix (e.g. if the path includes an extra
    # "runs-国赛" or "runs" segment that doesn't exist under results_dir).
    try:
        stem = parts[direction_idx:]
        # If the stem starts with a "runs*" wrapper segment, strip it
        if stem and (stem[0] in ("runs", "runs-国赛", "runs-研赛") or stem[0].startswith("runs")):
            stem = stem[1:]
        if stem:
            repaired2 = (results_dir / Path(*stem)).resolve()
            if repaired2.exists():
                return repaired2
    except Exception:
        pass

    return path


def _validate_mapping_structure(mapping: dict[str, Any], rubric_entries: list[dict[str, Any]], mapping_path: Path) -> None:
    source_rubrics = mapping.get("source_rubrics")
    selected_order = mapping.get("selected_criteria_order")
    families = mapping.get("families")
    if not isinstance(source_rubrics, list) or not source_rubrics:
        raise ValueError(f"Mapping missing source_rubrics: {mapping_path}")
    if not isinstance(selected_order, list) or not selected_order:
        raise ValueError(f"Mapping missing selected_criteria_order: {mapping_path}")
    if not isinstance(families, list) or not families:
        raise ValueError(f"Mapping missing families: {mapping_path}")
    if len(selected_order) != len(rubric_entries):
        raise ValueError(
            f"selected_criteria_order length {len(selected_order)} does not match aggregated rubric length {len(rubric_entries)}"
        )


def _build_selected_items(
    rubric_entries: list[dict[str, Any]],
    mapping: dict[str, Any],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    selected_order = mapping["selected_criteria_order"]
    rubric_by_id = {str(item["criterion_id"]): item for item in rubric_entries}

    selected_items: list[dict[str, Any]] = []
    selected_index: dict[str, dict[str, Any]] = {}
    for entry in selected_order:
        if not isinstance(entry, dict):
            raise ValueError("selected_criteria_order items must be objects.")
        criterion_id = str(entry.get("criterion_id", "")).strip()
        source_key = str(entry.get("source_key", "")).strip()
        source_criterion_id = str(entry.get("source_criterion_id", "")).strip()
        if not criterion_id or not source_key or not source_criterion_id:
            raise ValueError("selected_criteria_order item missing criterion_id/source_key/source_criterion_id.")
        rubric_item = rubric_by_id.get(criterion_id)
        if rubric_item is None:
            raise ValueError(f"criterion_id {criterion_id} from mapping not found in aggregated rubric.")
        full_score = float(rubric_item.get("full_score", entry.get("full_score", 0)))
        item = {
            "criterion_id": criterion_id,
            "title": str(rubric_item.get("title", "")),
            "criterion_intent": str(rubric_item.get("criterion_intent", "")),
            "full_score": full_score,
            "source_key": source_key,
            "source_criterion_id": source_criterion_id,
            "evaluation_method": rubric_item.get("evaluation_method", []),
            "key_checks": rubric_item.get("key_checks", []),
            "failure_tests": rubric_item.get("failure_tests", []),
            "scoring_guidance": str(rubric_item.get("scoring_guidance", "")),
        }
        if criterion_id in selected_index:
            raise ValueError(f"Duplicate criterion_id in selected order: {criterion_id}")
        selected_items.append(item)
        selected_index[criterion_id] = item
    return selected_items, selected_index


def _load_source_rubric_totals(
    mapping: dict[str, Any],
    *,
    results_dir: Path,
) -> tuple[dict[str, float], dict[str, str], dict[str, dict[str, dict[str, Any]]]]:
    totals: dict[str, float] = {}
    paths: dict[str, str] = {}
    criterion_indexes: dict[str, dict[str, dict[str, Any]]] = {}

    for source_rubric in mapping["source_rubrics"]:
        if not isinstance(source_rubric, dict):
            raise ValueError("source_rubrics items must be objects.")
        source_key = str(source_rubric.get("source_key", "")).strip()
        raw_path = str(source_rubric.get("path", "")).strip()
        if not source_key or not raw_path:
            raise ValueError("source_rubrics item missing source_key/path.")
        rubric_path = _repair_source_rubric_path(raw_path, results_dir)
        entries, index = _normalize_source_rubric(_read_json(rubric_path), rubric_path)
        total = sum(float(item.get("full_score", 0)) for item in entries)
        if total <= 0:
            raise ValueError(f"Source rubric has non-positive total full score: {rubric_path}")
        totals[source_key] = total
        paths[source_key] = str(rubric_path)
        criterion_indexes[source_key] = index
    return totals, paths, criterion_indexes


def _validate_selected_against_sources(
    selected_items: list[dict[str, Any]],
    source_totals: dict[str, float],
    source_indexes: dict[str, dict[str, dict[str, Any]]],
) -> None:
    for item in selected_items:
        source_key = item["source_key"]
        source_criterion_id = item["source_criterion_id"]
        if source_key not in source_totals:
            raise ValueError(f"Unknown source_key in selected items: {source_key}")
        source_criterion = source_indexes[source_key].get(source_criterion_id)
        if source_criterion is None:
            raise ValueError(f"Unknown source criterion {source_key}:{source_criterion_id}")
        source_full_score = float(source_criterion.get("full_score", 0))
        if abs(source_full_score - float(item["full_score"])) > 1e-9:
            raise ValueError(
                f"Full score mismatch for {item['criterion_id']} vs source {source_key}:{source_criterion_id}: "
                f"{item['full_score']} != {source_full_score}"
            )


def _build_prompt_payload(
    *,
    problem_id: str,
    problem_text: str,
    problem_analysis_text: str,
    report_text: str,
    selected_items: list[dict[str, Any]],
) -> dict[str, Any]:
    rubric_payload = [
        {
            "criterion_id": item["criterion_id"],
            "title": item["title"],
            "full_score": item["full_score"],
            "criterion_intent": item["criterion_intent"],
            "evaluation_method": item["evaluation_method"],
            "key_checks": item["key_checks"],
            "failure_tests": item["failure_tests"],
            "scoring_guidance": item["scoring_guidance"],
        }
        for item in selected_items
    ]
    return {
        "task": "Evaluate one solution report using all selected criteria from an aggregated rubric.",
        "problem_id": problem_id,
        "instructions": [
            "Score every criterion independently.",
            "For each criterion, first determine the reason from evidence, then assign the score.",
            "Each scored item must include criterion_id, reason, and awarded_score.",
            "Reasons must be Chinese and concise, usually 1-3 sentences.",
            "Use only evidence from the provided problem materials, problem analysis, rubric, and report.",
            "Do not output markdown. Return JSON only.",
        ],
        "output_schema": {
            "scored_items": [
                {
                    "criterion_id": "string",
                    "reason": "string",
                    "awarded_score": "number",
                }
            ]
        },
        "context": {
            "problem_materials": problem_text,
            "problem_analysis": problem_analysis_text,
            "aggregated_selected_rubric": rubric_payload,
            "solution_report": report_text,
        },
    }


def _require_list(response: dict[str, Any], field_name: str) -> list[Any]:
    value = response.get(field_name)
    if not isinstance(value, list):
        raise LLMClientError(f"LLM response missing list field: {field_name}")
    return value


def _number_field(item: dict[str, Any], *names: str) -> float:
    for name in names:
        value = item.get(name)
        if isinstance(value, (int, float)):
            return float(value)
    raise LLMClientError(f"Missing numeric score field in item: {item}")


def _validate_scored_items(
    scored_items: list[Any],
    selected_items: list[dict[str, Any]],
    selected_index: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    normalized_items: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    expected_ids = [item["criterion_id"] for item in selected_items]

    for raw_item in scored_items:
        if not isinstance(raw_item, dict):
            raise LLMClientError("Each scored_items item must be an object.")
        criterion_id = str(raw_item.get("criterion_id", "")).strip()
        if not criterion_id:
            raise LLMClientError("scored_items item missing criterion_id.")
        if criterion_id in seen_ids:
            raise LLMClientError(f"Duplicate scored criterion: {criterion_id}")
        seen_ids.add(criterion_id)
        if criterion_id not in selected_index:
            raise LLMClientError(f"Unknown criterion_id returned by model: {criterion_id}")

        full_score = float(selected_index[criterion_id]["full_score"])
        awarded_score = _number_field(raw_item, "awarded_score", "score")
        if awarded_score < 0 or awarded_score > full_score + 1e-9:
            raise LLMClientError(
                f"Score out of range for {criterion_id}: {awarded_score} not in [0, {full_score}]"
            )
        normalized_items.append(
            {
                **selected_index[criterion_id],
                "awarded_score": awarded_score,
                "reason": str(raw_item.get("reason", "")).strip(),
            }
        )

    if seen_ids != set(expected_ids):
        missing = [criterion_id for criterion_id in expected_ids if criterion_id not in seen_ids]
        extras = [criterion_id for criterion_id in seen_ids if criterion_id not in set(expected_ids)]
        raise LLMClientError(f"scored_items do not match expected criteria. missing={missing}, extras={extras}")

    items_by_id = {item["criterion_id"]: item for item in normalized_items}
    return [items_by_id[criterion_id] for criterion_id in expected_ids]


def _attach_normalized_contributions(
    scored_items: list[dict[str, Any]],
    source_totals: dict[str, float],
) -> tuple[list[dict[str, Any]], dict[str, dict[str, float]]]:
    by_id: dict[str, dict[str, float]] = {}
    enriched: list[dict[str, Any]] = []
    for item in scored_items:
        source_total = float(source_totals[item["source_key"]])
        normalized_score = 100.0 * float(item["awarded_score"]) / source_total
        normalized_full = 100.0 * float(item["full_score"]) / source_total
        updated = {
            **item,
            "source_rubric_total_full_score": source_total,
            "normalized_score_contribution": round(normalized_score, 6),
            "normalized_full_contribution": round(normalized_full, 6),
        }
        enriched.append(updated)
        by_id[item["criterion_id"]] = {
            "normalized_score_contribution": normalized_score,
            "normalized_full_contribution": normalized_full,
        }
    return enriched, by_id


def _compute_family_scores(
    mapping: dict[str, Any],
    values_by_id: dict[str, dict[str, float]],
    *,
    score_key: str,
    full_score_key: str,
) -> tuple[list[dict[str, Any]], float, float, float]:
    families_payload: list[dict[str, Any]] = []
    raw_score_sum = 0.0
    raw_full_sum = 0.0

    for family in mapping["families"]:
        if not isinstance(family, dict):
            raise ValueError("families items must be objects.")
        family_id = str(family.get("family_id", "")).strip()
        title = str(family.get("title", "")).strip()
        family_type = str(family.get("family_type", "")).strip()
        if family_type == "sum":
            criterion_ids = family.get("criterion_ids")
            if not isinstance(criterion_ids, list) or not criterion_ids:
                raise ValueError(f"sum family {family_id} missing criterion_ids.")
            family_score = sum(values_by_id[str(cid)][score_key] for cid in criterion_ids)
            family_full = sum(values_by_id[str(cid)][full_score_key] for cid in criterion_ids)
            raw_score_sum += family_score
            raw_full_sum += family_full
            families_payload.append(
                {
                    "family_id": family_id,
                    "title": title,
                    "family_type": family_type,
                    "family_score": round(family_score, 6),
                    "family_full_score": round(family_full, 6),
                    "criterion_ids": [str(cid) for cid in criterion_ids],
                }
            )
            continue

        if family_type != "or_group":
            raise ValueError(f"Unsupported family_type: {family_type}")
        routes = family.get("routes")
        if not isinstance(routes, list) or not routes:
            raise ValueError(f"or_group family {family_id} missing routes.")

        route_payloads: list[dict[str, Any]] = []
        best_route_id = None
        best_route_score = None
        family_full = None
        for route in routes:
            if not isinstance(route, dict):
                raise ValueError(f"Invalid route in family {family_id}")
            route_id = str(route.get("route_id", "")).strip()
            criterion_ids = route.get("criterion_ids")
            if not isinstance(criterion_ids, list) or not criterion_ids:
                raise ValueError(f"route {route_id} in family {family_id} missing criterion_ids.")
            route_score = sum(values_by_id[str(cid)][score_key] for cid in criterion_ids)
            route_full = sum(values_by_id[str(cid)][full_score_key] for cid in criterion_ids)
            route_payloads.append(
                {
                    "route_id": route_id,
                    "criterion_ids": [str(cid) for cid in criterion_ids],
                    "route_score": round(route_score, 6),
                    "route_full_score": round(route_full, 6),
                }
            )
            if best_route_score is None or route_score > best_route_score:
                best_route_score = route_score
                best_route_id = route_id
            if family_full is None or route_full > family_full:
                family_full = route_full

        assert best_route_score is not None
        assert family_full is not None
        raw_score_sum += best_route_score
        raw_full_sum += family_full
        families_payload.append(
            {
                "family_id": family_id,
                "title": title,
                "family_type": family_type,
                "family_score": round(best_route_score, 6),
                "family_full_score": round(family_full, 6),
                "selected_route_id": best_route_id,
                "routes": route_payloads,
            }
        )

    final_score = 0.0 if raw_full_sum <= 0 else round(100.0 * raw_score_sum / raw_full_sum, 2)
    return families_payload, round(raw_score_sum, 6), round(raw_full_sum, 6), final_score


def _render_markdown(
    *,
    problem_id: str,
    report_path: Path,
    final_score_100: float,
    aggregated_raw_score: float,
    aggregated_raw_full_score: float,
    families: list[dict[str, Any]],
    items: list[dict[str, Any]],
) -> str:
    lines = [
        f"题目: {problem_id}",
        f"报告: {report_path}",
        f"最终得分: {final_score_100:.2f} / 100",
        f"聚合中间值: {aggregated_raw_score:.6f} / {aggregated_raw_full_score:.6f}",
        "",
        "说明: 先在各原始 rubric 内按总分归一化，再按 aggregated plan 的 family 结构聚合。",
    ]

    lines.extend(["", "Family 汇总:", "| Family | 得分 | 满分 | 路线 |", "| --- | ---: | ---: | --- |"])
    for family in families:
        route_label = "-"
        if family["family_type"] == "or_group":
            route_label = str(family.get("selected_route_id", "-"))
        lines.append(
            f"| {family['family_id']} | {float(family['family_score']):.6f} | {float(family['family_full_score']):.6f} | {route_label} |"
        )

    lines.extend(
        [
            "",
            "| 标号 | 得分 | 百分制贡献 | 理由 |",
            "| --- | ---: | ---: | --- |",
        ]
    )
    for item in items:
        reason = str(item["reason"]).replace("\n", " ").strip() or "未提供理由。"
        lines.append(
            f"| {item['criterion_id']} | {float(item['awarded_score']):.2f} / {float(item['full_score']):.2f} | "
            f"{float(item['normalized_score_contribution']):.6f} / {float(item['normalized_full_contribution']):.6f} | {reason} |"
        )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate one report with aggregated rubric, normalize scores inside each original rubric, then aggregate by family structure."
    )
    parser.add_argument("--report", required=True, help="Path to the solution report markdown/text.")
    parser.add_argument("--problem-path", required=True, help="Path to problem materials file or directory.")
    parser.add_argument("--problem-analysis", required=True, help="Path to problem analysis file or directory.")
    parser.add_argument("--rubric", required=True, help="Path to aggregated_refined_rubric.json")
    parser.add_argument(
        "--rubric-mapping",
        default=None,
        help="Path to aggregated_refined_rubric_mapping.json. Defaults to sibling *_mapping.json.",
    )
    parser.add_argument("--problem-id", default=None)
    parser.add_argument("--output-dir", default=None)
    parser.add_argument("--output-stem", default=None)
    parser.add_argument("--dotenv-path", default=str(ROOT / ".env"))
    parser.add_argument("--llm-config-json", default=None)
    parser.add_argument("--provider", default="deepseek_chat")
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--temperature", type=float, default=0.3)
    parser.add_argument("--max-retries", type=int, default=3)
    args = parser.parse_args()

    report_path = Path(args.report).resolve()
    rubric_path = Path(args.rubric).resolve()
    rubric_mapping_path = (
        Path(args.rubric_mapping).resolve()
        if args.rubric_mapping
        else _default_mapping_path(rubric_path)
    )
    if not rubric_mapping_path.exists():
        raise FileNotFoundError(
            f"Rubric mapping not found: {rubric_mapping_path}. "
            "This script needs the mapping file to recover source rubrics for in-rubric normalization."
        )

    problem_id = _derive_problem_id(args, rubric_path)
    output_dir = Path(args.output_dir).resolve() if args.output_dir else _default_output_dir(problem_id)
    output_dir.mkdir(parents=True, exist_ok=True)
    output_stem = args.output_stem or _default_output_stem(report_path, problem_id)
    markdown_output_path = output_dir / f"{output_stem}_score.md"
    json_output_path = output_dir / f"{output_stem}_score.json"

    report_text = _read_path_text(report_path, label="report")
    problem_text = _read_path_text(Path(args.problem_path), label="problem materials")
    problem_analysis_text = _read_path_text(Path(args.problem_analysis), label="problem analysis")
    rubric_entries = _normalize_rubric(_read_json(rubric_path), rubric_path)
    mapping = _read_json(rubric_mapping_path)
    if not isinstance(mapping, dict):
        raise ValueError(f"Rubric mapping root must be an object: {rubric_mapping_path}")
    _validate_mapping_structure(mapping, rubric_entries, rubric_mapping_path)

    selected_items, selected_index = _build_selected_items(rubric_entries, mapping)
    source_totals, source_paths, source_indexes = _load_source_rubric_totals(
        mapping,
        results_dir=rubric_mapping_path.parent,
    )
    _validate_selected_against_sources(selected_items, source_totals, source_indexes)

    prompt_payload = _build_prompt_payload(
        problem_id=problem_id,
        problem_text=problem_text,
        problem_analysis_text=problem_analysis_text,
        report_text=report_text,
        selected_items=selected_items,
    )

    config = _resolve_config(args)
    client = OpenAICompatibleClient(config.llm)
    print(f"calling model: {config.llm.model}...")
    response = client.chat_json(
        SYSTEM_PROMPT,
        json.dumps(prompt_payload, ensure_ascii=False, indent=2),
        temperature=args.temperature,
    )

    scored_items_raw = _require_list(response, "scored_items")
    scored_items = _validate_scored_items(scored_items_raw, selected_items, selected_index)

    raw_by_id = {
        item["criterion_id"]: {
            "awarded_score": float(item["awarded_score"]),
            "full_score": float(item["full_score"]),
        }
        for item in scored_items
    }
    raw_family_payload, raw_aggregated_score, raw_aggregated_full_score, _ = _compute_family_scores(
        mapping,
        raw_by_id,
        score_key="awarded_score",
        full_score_key="full_score",
    )

    scored_items, normalized_by_id = _attach_normalized_contributions(scored_items, source_totals)
    normalized_family_payload, normalized_aggregated_score, normalized_aggregated_full_score, final_score_100 = (
        _compute_family_scores(
            mapping,
            normalized_by_id,
            score_key="normalized_score_contribution",
            full_score_key="normalized_full_contribution",
        )
    )

    output_payload = {
        "problem_id": problem_id,
        "report_path": str(report_path),
        "rubric_path": str(rubric_path),
        "rubric_mapping_path": str(rubric_mapping_path),
        "source_rubric_totals": [
            {
                "source_key": source_key,
                "source_rubric_path": source_paths[source_key],
                "source_total_full_score": round(float(source_totals[source_key]), 6),
            }
            for source_key in sorted(source_totals.keys())
        ],
        "raw_aggregated_score": raw_aggregated_score,
        "raw_aggregated_full_score": raw_aggregated_full_score,
        "families": raw_family_payload,
        "items": [
            {
                key: value
                for key, value in item.items()
                if key not in {"normalized_score_contribution", "normalized_full_contribution"}
            }
            for item in scored_items
        ],
    }
    markdown = _render_markdown(
        problem_id=problem_id,
        report_path=report_path,
        final_score_100=final_score_100,
        aggregated_raw_score=normalized_aggregated_score,
        aggregated_raw_full_score=normalized_aggregated_full_score,
        families=normalized_family_payload,
        items=scored_items,
    )

    write_json(json_output_path, output_payload)
    markdown_output_path.write_text(markdown, encoding="utf-8")
    print(json_output_path)
    print(markdown_output_path)


if __name__ == "__main__":
    main()
