from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from rubric_workflow.services.env import load_app_config
from rubric_workflow.services.llm_client import LLMClientError, OpenAICompatibleClient


SYSTEM_PROMPT = """You are a rubric-aggregation planner.

Your job is ONLY to build a structure plan that organizes existing criteria from multiple source rubrics.
You must NOT rewrite, paraphrase, merge text, or invent new criteria wording.
You must only:
- choose which existing criteria to keep
- decide their order
- organize them into additive families or OR-groups
- explain how omitted duplicate criteria are represented
- copy source_key and source_criterion_id exactly as given in the source rubrics

Aggregation principles:
1. If two criteria are essentially the same check on the same object, keep only one representative.
2. If two criteria evaluate different non-substitutable abilities, keep both.
3. If different criteria or routes serve the same scoring target and any one route is sufficient, place them in an OR-group.
4. Do not drop important original obligations without explicitly covering them through selection or representation.
5. Do not edit criterion wording. The downstream code will copy original criterion objects exactly.
6. Use a strict full-coverage test before marking a criterion as represented_by:
   every substantive check in the omitted criterion must be covered by the retained criterion or retained criteria.
7. represented_by may point to multiple retained criteria when a composite criterion is fully covered only in combination.
8. If two criteria are related and partially overlapping, prefer keeping the stronger representative criterion and mark the other as represented_by, unless the omitted criterion has essential checks not reasonably covered.
9. Prefer a simpler final structure: avoid keeping multiple related criteria unless they clearly evaluate independent, non-substitutable abilities.
10. Direction-specific criteria should be organized as OR-groups when they correspond to alternative solution routes, such as an optimization-search route versus a robustness-decision route.
11. Use OR-groups only for alternative routes to the same scoring target. Do not use OR-groups for complementary checks.
12. A selected criterion may appear in exactly one place in families.
13. In an OR-group family, a criterion may belong to only one route.
14. Do not repeat the same source criterion in multiple routes of the same family.
15. Do not repeat the same source criterion twice anywhere in families.
16. Before returning, perform a duplicate-membership check across all families and routes and remove any repeated membership.
17. Interpret independent ability narrowly. It means a distinct scoring target or a distinct failure mode that can succeed or fail separately.
18. Do not treat step-by-step checks within one route as independent just because they cover different pipeline stages such as data preparation, modeling, calibration, validation, transfer, or optimization substeps.
19. Within one route, if several criteria together describe one broader method obligation, prefer one stronger representative criterion and mark the narrower step-specific criteria as represented_by.
20. Do not keep both a broad criterion and its supporting sub-checks unless the supporting criterion has an essential failure mode not already covered.
21. Aggressively compress same-route criteria. Keep multiple retained criteria in one route only when each one adds a distinct non-substitutable obligation.
22. Do not preserve a criterion merely because it is more explicit, detailed, or operational. Preserve it only if dropping it would lose a scoring obligation.
23. Correctness of the solution method and solution process has priority over meta-analysis. Prefer criteria about formulation correctness, derivation correctness, algorithmic correctness, constraint satisfaction, physically/mathematically valid computation, and final decision/output construction.
24. Treat reasonableness analysis, validation analysis, sensitivity analysis, robustness analysis, uncertainty analysis, assumptions, limitations, reproducibility, transparency, and internal-consistency discussion as secondary by default.
25. Keep a secondary analysis criterion only if it is necessary to judge whether the solution itself is correct, or if it captures a distinct correctness-critical failure mode not already covered.
26. If an analysis-style criterion only strengthens confidence in an answer but does not change whether the answer is correct, prefer omitting it or marking it as represented_by.
27. Do not preserve multiple analysis-style criteria within the same route. Usually keep at most one such criterion for a route, and often keep none.
28. Copy every source_criterion_id exactly. Do not shorten, rename, normalize, paraphrase, or change letter case.

Return only valid JSON.
"""


AUDIT_SYSTEM_PROMPT = """You are a strict auditor of a rubric-aggregation plan.

You will receive:
- the source rubrics
- a draft aggregation plan

Your job is to return a corrected full plan in the same JSON schema.
You must NOT rewrite criterion wording or invent new criteria.
You must copy source_key and source_criterion_id exactly as given in the source rubrics.

Audit rules:
1. Same object and same substantive meaning -> one representative is allowed.
2. Different non-substitutable abilities -> keep both only when they are clearly independent and not reasonably represented by a stronger retained criterion.
3. Alternative methods/routes for the same scoring target -> use an OR-group, especially for direction-specific solution routes such as optimization-search versus robustness-decision.
4. represented_by is allowed only when the omitted criterion is fully covered by the retained criterion or retained criteria.
5. represented_by may include multiple retained criteria if joint coverage is required.
6. Do not collapse broad reliability criteria into a narrower verification criterion if they also include sensitivity analysis, model comparison, assumption assessment, internal consistency, completeness, or other distinct checks not explicitly covered.
7. Do not collapse a criterion just because it is thematically related.
8. Prefer a simpler structure with stronger representative criteria when full or reasonable coverage exists.
9. If uncertain, preserve rather than merge.
10. A selected criterion may appear in exactly one place in families.
11. In an OR-group family, a criterion may belong to only one route.
12. Do not repeat the same source criterion in multiple routes of the same family.
13. Do not repeat the same source criterion twice anywhere in families.
14. Before returning, perform a duplicate-membership check across all families and routes and remove any repeated membership.
15. Interpret independent ability narrowly. It means a distinct scoring target or a distinct failure mode that can succeed or fail separately.
16. Do not treat step-by-step checks within one route as independent just because they cover different pipeline stages such as data preparation, modeling, calibration, validation, transfer, or optimization substeps.
17. Within one route, if several criteria together describe one broader method obligation, prefer one stronger representative criterion and mark the narrower step-specific criteria as represented_by.
18. Do not keep both a broad criterion and its supporting sub-checks unless the supporting criterion has an essential failure mode not already covered.
19. Aggressively compress same-route criteria. Keep multiple retained criteria in one route only when each one adds a distinct non-substitutable obligation.
20. If uncertain whether a narrower criterion adds a truly distinct obligation beyond a broader retained criterion, merge it rather than preserve it.
21. Correctness of the solution method and solution process has priority over meta-analysis. Prefer criteria about formulation correctness, derivation correctness, algorithmic correctness, constraint satisfaction, physically/mathematically valid computation, and final decision/output construction.
22. Treat reasonableness analysis, validation analysis, sensitivity analysis, robustness analysis, uncertainty analysis, assumptions, limitations, reproducibility, transparency, and internal-consistency discussion as secondary by default.
23. Keep a secondary analysis criterion only if it is necessary to judge whether the solution itself is correct, or if it captures a distinct correctness-critical failure mode not already covered.
24. If an analysis-style criterion only strengthens confidence in an answer but does not change whether the answer is correct, omit it or mark it as represented_by.
25. Do not preserve multiple analysis-style criteria within the same route. Usually keep at most one such criterion for a route, and often keep none.
26. Copy every source_criterion_id exactly. Do not shorten, rename, normalize, paraphrase, or change letter case.

Return only valid JSON for the corrected full plan.
"""

LLM_TEMPERATURE = 1.0


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _make_ref(source_key: str, criterion_id: str) -> str:
    return f"{source_key}:{criterion_id}"


def _parse_ref(ref: str) -> tuple[str, str]:
    if ":" not in ref:
        raise ValueError(f"Invalid criterion ref: {ref}")
    source_key, criterion_id = ref.split(":", 1)
    return source_key, criterion_id


def _parse_rubric_arg(raw: str, auto_index: int) -> tuple[str, Path]:
    if "=" in raw:
        key, value = raw.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Invalid rubric key in: {raw}")
        return key, Path(value).resolve()
    return f"R{auto_index}", Path(raw).resolve()


def _round_number_from_parts(parts: tuple[str, ...]) -> int | None:
    for part in parts:
        match = re.fullmatch(r"round_(\d+)", part)
        if match:
            return int(match.group(1))
    return None


def _direction_key_from_name(name: str, fallback_index: int) -> str:
    match = re.match(r"output_direction_(\d+)", name)
    if match:
        return f"D{int(match.group(1)):02d}"
    return f"D{fallback_index:02d}"


def _discover_rubrics_from_results_dir(results_dir: Path, min_round: int) -> dict[str, Path]:
    results_dir = results_dir.resolve()
    if not results_dir.is_dir():
        raise ValueError(f"Results directory does not exist: {results_dir}")

    best_by_direction: dict[str, tuple[int, Path]] = {}
    for path in results_dir.rglob("refined_rubric.json"):
        try:
            relative_parts = path.resolve().relative_to(results_dir).parts
        except ValueError:
            continue
        if not relative_parts:
            continue
        round_number = _round_number_from_parts(relative_parts)
        if round_number is None or round_number < min_round:
            continue
        direction_name = relative_parts[0]
        current = best_by_direction.get(direction_name)
        if current is None or round_number > current[0]:
            best_by_direction[direction_name] = (round_number, path.resolve())

    rubric_specs: dict[str, Path] = {}
    for index, direction_name in enumerate(sorted(best_by_direction.keys()), start=1):
        rubric_specs[_direction_key_from_name(direction_name, index)] = best_by_direction[direction_name][1]
    return rubric_specs


def _optional_list(value: Any, *, field_name: str) -> list[Any]:
    if value is None:
        return []
    if not isinstance(value, list):
        raise ValueError(f"{field_name} must be a list or null.")
    return value


def _normalize_nullable_string(value: Any) -> str | None:
    if value in {None, "", "null"}:
        return None
    return str(value)


def _load_source_rubrics(rubric_specs: dict[str, Path]) -> dict[str, dict[str, Any]]:
    loaded: dict[str, dict[str, Any]] = {}
    for source_key, path in rubric_specs.items():
        payload = _read_json(path)
        criteria = payload.get("criteria")
        if not isinstance(criteria, list) or not criteria:
            raise ValueError(f"Rubric {path} has no criteria list.")
        index = {}
        for item in criteria:
            criterion_id = str(item["criterion_id"])
            if criterion_id in index:
                raise ValueError(f"Duplicate criterion_id {criterion_id} in {path}")
            index[criterion_id] = item
        loaded[source_key] = {
            "path": path,
            "rubric_id": str(payload.get("rubric_id", source_key)),
            "criteria": criteria,
            "criterion_index": index,
        }
    return loaded


def _resolve_source_criterion_id(
    source_rubrics: dict[str, dict[str, Any]],
    source_key: str,
    raw_criterion_id: str,
) -> str:
    criterion_id = str(raw_criterion_id)
    criterion_index = source_rubrics[source_key]["criterion_index"]
    if criterion_id in criterion_index:
        return criterion_id

    case_insensitive_matches = [candidate for candidate in criterion_index if candidate.lower() == criterion_id.lower()]
    if len(case_insensitive_matches) == 1:
        return case_insensitive_matches[0]

    prefix_matches = [candidate for candidate in criterion_index if candidate.startswith(f"{criterion_id}_")]
    if len(prefix_matches) == 1:
        return prefix_matches[0]

    return criterion_id


def _source_rubric_summaries(source_rubrics: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    source_summaries = []
    for source_key, payload in source_rubrics.items():
        source_summaries.append(
            {
                "source_key": source_key,
                "rubric_id": payload["rubric_id"],
                "criteria": [
                    {
                        "criterion_id": item["criterion_id"],
                        "title": item["title"],
                        "criterion_intent": item["criterion_intent"],
                        "full_score": item["full_score"],
                        "key_checks": item.get("key_checks", []),
                        "scoring_guidance": item.get("scoring_guidance", ""),
                    }
                    for item in payload["criteria"]
                ],
            }
        )
    return source_summaries


def _required_output_schema() -> dict[str, Any]:
    return {
        "selected_criteria_order": [
            {"source_key": "R1", "source_criterion_id": "C1"}
        ],
        "families": [
            {
                "family_id": "F1",
                "title": "string",
                "family_type": "sum|or_group",
                "members": [{"source_key": "R1", "source_criterion_id": "C1"}],
                "routes": [
                    {
                        "route_id": "string",
                        "members": [{"source_key": "R1", "source_criterion_id": "C1"}],
                    }
                ],
            }
        ],
        "source_coverage": [
            {
                "source_key": "R1",
                "source_criterion_id": "C1",
                "decision": "selected|represented_by",
                "represented_by": [{"source_key": "R1", "source_criterion_id": "C1"}],
                "family_id": "F1",
                "route_id": "string|null",
                "reason": "string",
            }
        ],
    }


def _route_hints() -> list[dict[str, str]]:
    return [
        {
            "route_id": "optimization_route",
            "description": "Criteria about optimization method, search range, grid resolution, refinement, convergence, and near-optimality claims.",
        },
        {
            "route_id": "robustness_route",
            "description": "Criteria about robustness evaluation, parameter perturbation, multi-mode analysis, sensitivity statistics, and robustness-based decision.",
        },
    ]


def _prompt_payload(source_rubrics: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "task": "Build a structure-only aggregation plan for multiple source rubrics.",
        "requirements": [
            "Do not rewrite criterion wording.",
            "Only reference source criteria by source_key + criterion_id.",
            "Copy every source_criterion_id exactly. Do not shorten, rename, normalize, paraphrase, or change letter case.",
            "Use selection for retained criteria and representation for omitted duplicates.",
            "Before using represented_by, apply a strict full-coverage test: every substantive check in the omitted criterion must be covered.",
            "represented_by may include multiple retained criteria when joint coverage is necessary.",
            "Prefer stronger representative criteria over keeping multiple partially overlapping criteria.",
            "Keep multiple criteria only when they clearly evaluate independent, non-substitutable abilities.",
            "Interpret independent ability narrowly: it must be a distinct scoring target or distinct failure mode, not merely a different pipeline step.",
            "Do not treat modeling, calibration, validation, transfer, optimization, and similar same-route substeps as automatically independent.",
            "Within one route, prefer one broader stronger representative criterion over several narrower step-specific criteria.",
            "Do not keep both a broad criterion and its supporting sub-checks unless the supporting criterion adds an essential uncovered failure mode.",
            "Aggressively compress same-route criteria. Keep multiple retained criteria in one route only when each one adds a distinct non-substitutable obligation.",
            "Do not preserve a criterion merely because it is more explicit or detailed. Preserve it only if dropping it would lose a scoring obligation.",
            "Correctness of the solution method and solution process has priority over meta-analysis.",
            "Prefer criteria about formulation correctness, derivation correctness, algorithmic correctness, constraint satisfaction, physically or mathematically valid computation, and final decision or output construction.",
            "Treat reasonableness analysis, validation analysis, sensitivity analysis, robustness analysis, uncertainty analysis, assumptions, limitations, reproducibility, transparency, and internal-consistency discussion as secondary by default.",
            "Keep an analysis-style criterion only if it is necessary to judge whether the solution itself is correct, or if it adds a distinct correctness-critical failure mode not already covered.",
            "If an analysis-style criterion only increases confidence but does not change whether the answer is correct, omit it or mark it as represented_by.",
            "Do not preserve multiple analysis-style criteria within the same route. Usually keep at most one such criterion for a route, and often keep none.",
            "Use family_type=sum for additive criteria.",
            "Use family_type=or_group when multiple routes serve one target and either route suffices.",
            "Use OR-groups for route-specific alternatives such as optimization-route versus robustness-route when they target the same scoring goal.",
            "Use OR-groups only for alternative routes to the same target, not for complementary checks.",
            "A selected criterion may appear in exactly one place in families.",
            "In an OR-group family, a criterion may belong to only one route.",
            "Do not repeat the same source criterion in multiple routes of the same family.",
            "Do not repeat the same source criterion twice anywhere in families.",
            "Before returning, perform a duplicate-membership check across all families and routes.",
            "Every source criterion must appear exactly once in source_coverage.",
            "Every retained criterion must appear exactly once in selected_criteria_order.",
            "Every retained criterion must belong to exactly one family.",
            "Do not invent unsupported grouping logic.",
        ],
        "required_output_schema": _required_output_schema(),
        "route_hints": _route_hints(),
        "source_rubrics": _source_rubric_summaries(source_rubrics),
    }


def _audit_prompt_payload(source_rubrics: dict[str, dict[str, Any]], draft_plan: dict[str, Any]) -> dict[str, Any]:
    return {
        "task": "Audit and correct a draft aggregation plan for multiple source rubrics.",
        "requirements": [
            "Preserve the same output schema.",
            "Do not rewrite criterion wording.",
            "Only reference source criteria by source_key + criterion_id.",
            "Copy every source_criterion_id exactly. Do not shorten, rename, normalize, paraphrase, or change letter case.",
            "represented_by is valid only under strict full coverage.",
            "represented_by may include multiple retained criteria when joint coverage is required.",
            "Prefer stronger representative criteria over keeping multiple partially overlapping criteria.",
            "Keep multiple criteria only when they clearly evaluate independent, non-substitutable abilities.",
            "Interpret independent ability narrowly: it must be a distinct scoring target or distinct failure mode, not merely a different pipeline step.",
            "Do not treat modeling, calibration, validation, transfer, optimization, and similar same-route substeps as automatically independent.",
            "Within one route, prefer one broader stronger representative criterion over several narrower step-specific criteria.",
            "Do not keep both a broad criterion and its supporting sub-checks unless the supporting criterion adds an essential uncovered failure mode.",
            "Aggressively compress same-route criteria. Keep multiple retained criteria in one route only when each one adds a distinct non-substitutable obligation.",
            "If uncertain whether a narrower criterion adds a truly distinct obligation beyond a broader retained criterion, merge it rather than preserve it.",
            "Correctness of the solution method and solution process has priority over meta-analysis.",
            "Prefer criteria about formulation correctness, derivation correctness, algorithmic correctness, constraint satisfaction, physically or mathematically valid computation, and final decision or output construction.",
            "Treat reasonableness analysis, validation analysis, sensitivity analysis, robustness analysis, uncertainty analysis, assumptions, limitations, reproducibility, transparency, and internal-consistency discussion as secondary by default.",
            "Keep an analysis-style criterion only if it is necessary to judge whether the solution itself is correct, or if it adds a distinct correctness-critical failure mode not already covered.",
            "If an analysis-style criterion only increases confidence but does not change whether the answer is correct, omit it or mark it as represented_by.",
            "Do not preserve multiple analysis-style criteria within the same route. Usually keep at most one such criterion for a route, and often keep none.",
            "Use OR-groups for route-specific alternatives such as optimization-route versus robustness-route when they target the same scoring goal.",
            "Use OR-groups only for alternative routes to the same target.",
            "A selected criterion may appear in exactly one place in families.",
            "In an OR-group family, a criterion may belong to only one route.",
            "Do not repeat the same source criterion in multiple routes of the same family.",
            "Do not repeat the same source criterion twice anywhere in families.",
            "Before returning, perform a duplicate-membership check across all families and routes.",
            "Return a corrected full plan, not a diff.",
        ],
        "required_output_schema": _required_output_schema(),
        "route_hints": _route_hints(),
        "source_rubrics": _source_rubric_summaries(source_rubrics),
        "draft_plan": draft_plan,
    }


def _call_llm_json(system_prompt: str, payload: dict[str, Any], dotenv_path: Path) -> dict[str, Any]:
    config = load_app_config(dotenv_path)
    client = OpenAICompatibleClient(config.llm)
    user_prompt = json.dumps(payload, ensure_ascii=False, indent=2)
    return client.chat_json(system_prompt, user_prompt, temperature=LLM_TEMPERATURE)


def _call_llm_for_plan(source_rubrics: dict[str, dict[str, Any]], dotenv_path: Path) -> dict[str, Any]:
    return _call_llm_json(SYSTEM_PROMPT, _prompt_payload(source_rubrics), dotenv_path)


def _audit_llm_plan(
    source_rubrics: dict[str, dict[str, Any]],
    draft_plan: dict[str, Any],
    dotenv_path: Path,
) -> dict[str, Any]:
    return _call_llm_json(AUDIT_SYSTEM_PROMPT, _audit_prompt_payload(source_rubrics, draft_plan), dotenv_path)


def _normalize_selected_order(plan: dict[str, Any], source_rubrics: dict[str, dict[str, Any]]) -> list[str]:
    selected_refs: list[str] = []
    for item in plan.get("selected_criteria_order", []):
        if not isinstance(item, dict):
            raise ValueError("selected_criteria_order items must be objects.")
        source_key = str(item["source_key"])
        criterion_id = _resolve_source_criterion_id(source_rubrics, source_key, str(item["source_criterion_id"]))
        selected_refs.append(_make_ref(source_key, criterion_id))
    if not selected_refs:
        raise ValueError("selected_criteria_order is empty.")
    if len(set(selected_refs)) != len(selected_refs):
        raise ValueError("selected_criteria_order contains duplicates.")
    return selected_refs


def _normalize_source_coverage(plan: dict[str, Any], source_rubrics: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    coverage_items = plan.get("source_coverage", [])
    if not isinstance(coverage_items, list) or not coverage_items:
        raise ValueError("source_coverage must be a non-empty list.")

    normalized = []
    for item in coverage_items:
        if not isinstance(item, dict):
            raise ValueError("source_coverage items must be objects.")
        source_key = str(item["source_key"])
        source_criterion_id = _resolve_source_criterion_id(source_rubrics, source_key, str(item["source_criterion_id"]))
        represented_by = [
            _make_ref(
                str(ref["source_key"]),
                _resolve_source_criterion_id(
                    source_rubrics,
                    str(ref["source_key"]),
                    str(ref["source_criterion_id"]),
                ),
            )
            for ref in _optional_list(item.get("represented_by"), field_name="source_coverage.represented_by")
            if isinstance(ref, dict)
        ]
        normalized.append(
            {
                "source_ref": _make_ref(source_key, source_criterion_id),
                "decision": str(item.get("decision", "")).strip(),
                "represented_by": represented_by,
                "family_id": _normalize_nullable_string(item.get("family_id")),
                "route_id": _normalize_nullable_string(item.get("route_id")),
                "reason": str(item.get("reason", "")).strip(),
            }
        )
    return normalized


def _normalize_families(plan: dict[str, Any], source_rubrics: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    families = plan.get("families", [])
    if not isinstance(families, list) or not families:
        raise ValueError("families must be a non-empty list.")

    normalized = []
    for family in families:
        if not isinstance(family, dict):
            raise ValueError("family entries must be objects.")
        family_id = str(family["family_id"])
        family_type = str(family["family_type"])
        title = str(family["title"])
        if family_type not in {"sum", "or_group"}:
            raise ValueError(f"Unsupported family_type: {family_type}")

        if family_type == "sum":
            members = [
                _make_ref(
                    str(item["source_key"]),
                    _resolve_source_criterion_id(
                        source_rubrics,
                        str(item["source_key"]),
                        str(item["source_criterion_id"]),
                    ),
                )
                for item in _optional_list(family.get("members"), field_name=f"families[{family_id}].members")
                if isinstance(item, dict)
            ]
            if not members:
                fallback_members: list[str] = []
                for route in _optional_list(family.get("routes"), field_name=f"families[{family_id}].routes"):
                    if not isinstance(route, dict):
                        continue
                    for item in _optional_list(
                        route.get("members"),
                        field_name=f"families[{family_id}].routes[{route.get('route_id', 'unknown')}].members",
                    ):
                        if not isinstance(item, dict):
                            continue
                        fallback_members.append(
                            _make_ref(
                                str(item["source_key"]),
                                _resolve_source_criterion_id(
                                    source_rubrics,
                                    str(item["source_key"]),
                                    str(item["source_criterion_id"]),
                                ),
                            )
                        )
                members = list(dict.fromkeys(fallback_members))
            if not members:
                raise ValueError(f"sum family {family_id} has no members.")
            normalized.append(
                {
                    "family_id": family_id,
                    "title": title,
                    "family_type": family_type,
                    "members": members,
                    "routes": [],
                }
            )
            continue

        routes = []
        for route in _optional_list(family.get("routes"), field_name=f"families[{family_id}].routes"):
            if not isinstance(route, dict):
                raise ValueError(f"or_group route in {family_id} must be an object.")
            route_id = str(route["route_id"])
            members = [
                _make_ref(
                    str(item["source_key"]),
                    _resolve_source_criterion_id(
                        source_rubrics,
                        str(item["source_key"]),
                        str(item["source_criterion_id"]),
                    ),
                )
                for item in _optional_list(
                    route.get("members"),
                    field_name=f"families[{family_id}].routes[{route_id}].members",
                )
                if isinstance(item, dict)
            ]
            members = list(dict.fromkeys(members))
            if not members:
                continue
            routes.append({"route_id": route_id, "members": members})

        if len(routes) < 2:
            fallback_members = list(dict.fromkeys([ref for route in routes for ref in route["members"]]))
            if not fallback_members:
                fallback_members = [
                    _make_ref(
                        str(item["source_key"]),
                        _resolve_source_criterion_id(
                            source_rubrics,
                            str(item["source_key"]),
                            str(item["source_criterion_id"]),
                        ),
                    )
                    for item in _optional_list(family.get("members"), field_name=f"families[{family_id}].members")
                    if isinstance(item, dict)
                ]
                fallback_members = list(dict.fromkeys(fallback_members))
            if not fallback_members:
                raise ValueError(f"or_group family {family_id} must have at least one non-empty route or members.")
            normalized.append(
                {
                    "family_id": family_id,
                    "title": title,
                    "family_type": "sum",
                    "members": fallback_members,
                    "routes": [],
                }
            )
            continue
        normalized.append(
            {
                "family_id": family_id,
                "title": title,
                "family_type": family_type,
                "members": [],
                "routes": routes,
            }
        )

    return normalized


def _member_family_and_route_maps(families: list[dict[str, Any]]) -> tuple[dict[str, str], dict[str, str | None]]:
    family_by_ref: dict[str, str] = {}
    route_by_ref: dict[str, str | None] = {}
    for family in families:
        if family["family_type"] == "sum":
            for ref in family["members"]:
                family_by_ref[ref] = family["family_id"]
                route_by_ref[ref] = None
            continue
        for route in family["routes"]:
            for ref in route["members"]:
                family_by_ref[ref] = family["family_id"]
                route_by_ref[ref] = route["route_id"]
    return family_by_ref, route_by_ref


def _family_member_refs(family: dict[str, Any], route_id: str | None = None) -> list[str]:
    if family["family_type"] == "sum":
        return list(family["members"])
    if route_id is not None:
        for route in family["routes"]:
            if route["route_id"] == route_id:
                return list(route["members"])
    refs: list[str] = []
    for route in family["routes"]:
        refs.extend(route["members"])
    return list(dict.fromkeys(refs))


def _fill_missing_coverage_fields(
    coverage: list[dict[str, Any]],
    families: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    family_by_ref, route_by_ref = _member_family_and_route_maps(families)
    filled: list[dict[str, Any]] = []
    for item in coverage:
        updated = dict(item)
        if not updated["family_id"]:
            if updated["decision"] == "selected":
                updated["family_id"] = family_by_ref.get(updated["source_ref"])
            elif updated["represented_by"]:
                family_ids = {family_by_ref.get(ref) for ref in updated["represented_by"]}
                family_ids.discard(None)
                if len(family_ids) == 1:
                    updated["family_id"] = next(iter(family_ids))
        if updated["route_id"] is None and updated["decision"] == "selected":
            updated["route_id"] = route_by_ref.get(updated["source_ref"])
        filled.append(updated)
    return filled


def _next_auto_family_id(existing_family_ids: set[str]) -> str:
    index = 1
    while True:
        candidate = f"FAUTO{index}"
        if candidate not in existing_family_ids:
            return candidate
        index += 1


def _repair_plan_consistency(
    selected_refs: list[str],
    families: list[dict[str, Any]],
    coverage: list[dict[str, Any]],
) -> tuple[list[str], list[dict[str, Any]], list[dict[str, Any]]]:
    selected_list = list(selected_refs)
    selected_set = set(selected_list)
    families_list = list(families)
    coverage_list = [dict(item) for item in coverage]

    family_by_ref, route_by_ref = _member_family_and_route_maps(families_list)
    family_index = {family["family_id"]: family for family in families_list}
    existing_family_ids = set(family_index.keys())

    def promote_to_selected(item: dict[str, Any]) -> None:
        ref = item["source_ref"]
        nonlocal family_by_ref, route_by_ref
        if ref not in selected_set:
            selected_list.append(ref)
            selected_set.add(ref)
        if ref not in family_by_ref:
            family_id = _next_auto_family_id(existing_family_ids)
            existing_family_ids.add(family_id)
            family = {
                "family_id": family_id,
                "title": f"Auto-preserved {ref}",
                "family_type": "sum",
                "members": [ref],
                "routes": [],
            }
            families_list.append(family)
            family_index[family_id] = family
            family_by_ref[ref] = family_id
            route_by_ref[ref] = None
        item["decision"] = "selected"
        item["represented_by"] = []
        item["family_id"] = family_by_ref.get(ref)
        item["route_id"] = route_by_ref.get(ref)

    for item in coverage_list:
        ref = item["source_ref"]
        decision = item["decision"]

        if ref in selected_set:
            promote_to_selected(item)
            continue

        if decision not in {"selected", "represented_by"}:
            decision = "represented_by" if item["represented_by"] else ""

        represented_by = [candidate for candidate in item["represented_by"] if candidate in selected_set]
        if represented_by:
            item["decision"] = "represented_by"
            item["represented_by"] = represented_by
            continue

        family_id = item["family_id"]
        route_id = item["route_id"]
        family = family_index.get(family_id) if family_id else None
        if family is not None:
            inferred = [candidate for candidate in _family_member_refs(family, route_id) if candidate in selected_set]
            if inferred:
                item["decision"] = "represented_by"
                item["represented_by"] = inferred
                continue

        if decision == "selected":
            promote_to_selected(item)
            continue

        promote_to_selected(item)

    return selected_list, families_list, coverage_list


def _validate_plan(
    source_rubrics: dict[str, dict[str, Any]],
    selected_refs: list[str],
    families: list[dict[str, Any]],
    coverage: list[dict[str, Any]],
) -> None:
    all_source_refs = {
        _make_ref(source_key, criterion_id)
        for source_key, payload in source_rubrics.items()
        for criterion_id in payload["criterion_index"].keys()
    }

    unknown_selected = set(selected_refs) - all_source_refs
    if unknown_selected:
        raise ValueError(f"selected_criteria_order contains unknown refs: {sorted(unknown_selected)}")

    family_ids = [item["family_id"] for item in families]
    if len(set(family_ids)) != len(family_ids):
        raise ValueError("Duplicate family_id detected.")

    selected_ref_usage: dict[str, str] = {}
    for family in families:
        if family["family_type"] == "sum":
            refs = family["members"]
            for ref in refs:
                if ref not in selected_refs:
                    raise ValueError(f"{ref} appears in family {family['family_id']} but is not selected.")
                if ref in selected_ref_usage:
                    raise ValueError(f"{ref} appears in multiple families.")
                selected_ref_usage[ref] = family["family_id"]
            continue

        route_member_refs: set[str] = set()
        for route in family["routes"]:
            for ref in route["members"]:
                if ref not in selected_refs:
                    raise ValueError(f"{ref} appears in family {family['family_id']} but is not selected.")
                if ref in route_member_refs:
                    raise ValueError(f"{ref} repeats inside or_group family {family['family_id']}.")
                route_member_refs.add(ref)
                if ref in selected_ref_usage:
                    raise ValueError(f"{ref} appears in multiple families.")
                selected_ref_usage[ref] = family["family_id"]

    if set(selected_refs) != set(selected_ref_usage.keys()):
        missing = sorted(set(selected_refs) - set(selected_ref_usage.keys()))
        extra = sorted(set(selected_ref_usage.keys()) - set(selected_refs))
        raise ValueError(f"Selected criteria do not match family membership. missing={missing}, extra={extra}")

    coverage_refs = [item["source_ref"] for item in coverage]
    if len(set(coverage_refs)) != len(coverage_refs):
        raise ValueError("source_coverage contains duplicate source criteria.")
    if set(coverage_refs) != all_source_refs:
        missing = sorted(all_source_refs - set(coverage_refs))
        extra = sorted(set(coverage_refs) - all_source_refs)
        raise ValueError(f"source_coverage does not cover all source criteria. missing={missing}, extra={extra}")

    for item in coverage:
        if item["decision"] not in {"selected", "represented_by"}:
            raise ValueError(f"Unsupported decision in source_coverage: {item['decision']}")
        if item["decision"] == "selected":
            if item["family_id"] not in set(family_ids):
                raise ValueError(f"Unknown family_id in source_coverage: {item['family_id']}")
            if item["source_ref"] not in selected_refs:
                raise ValueError(f"source_coverage marks {item['source_ref']} as selected but it is not selected.")
        if item["decision"] == "represented_by":
            if item["family_id"] is not None and item["family_id"] not in set(family_ids):
                raise ValueError(f"Unknown family_id in source_coverage: {item['family_id']}")
            if not item["represented_by"]:
                raise ValueError(f"represented_by coverage for {item['source_ref']} is empty.")
            unknown_targets = set(item["represented_by"]) - set(selected_refs)
            if unknown_targets:
                raise ValueError(f"represented_by for {item['source_ref']} points to unknown selected refs: {sorted(unknown_targets)}")


def _build_criterion_id_map(selected_refs: list[str], prefix: str) -> dict[str, str]:
    width = max(2, len(str(len(selected_refs))))
    return {ref: f"{prefix}{index:0{width}d}" for index, ref in enumerate(selected_refs, start=1)}


def _clone_selected_criteria(
    source_rubrics: dict[str, dict[str, Any]],
    selected_refs: list[str],
    criterion_id_map: dict[str, str],
) -> list[dict[str, Any]]:
    cloned = []
    for ref in selected_refs:
        source_key, source_criterion_id = _parse_ref(ref)
        criterion = copy.deepcopy(source_rubrics[source_key]["criterion_index"][source_criterion_id])
        criterion["criterion_id"] = criterion_id_map[ref]
        cloned.append(criterion)
    return cloned


def _score_expr_for_ids(criterion_ids: list[str]) -> str:
    if len(criterion_ids) == 1:
        return f"score({criterion_ids[0]})"
    return " + ".join(f"score({criterion_id})" for criterion_id in criterion_ids)


def _ratio_expr_for_ids(criterion_ids: list[str], denominator: float) -> str:
    score_expr = _score_expr_for_ids(criterion_ids)
    if len(criterion_ids) == 1:
        return f"{score_expr} / {denominator:g}"
    return f"({score_expr}) / {denominator:g}"


def _build_mapping_payload(
    source_rubrics: dict[str, dict[str, Any]],
    selected_refs: list[str],
    criterion_id_map: dict[str, str],
    families: list[dict[str, Any]],
    coverage: list[dict[str, Any]],
) -> dict[str, Any]:
    criterion_full_scores = {}
    for ref in selected_refs:
        source_key, source_criterion_id = _parse_ref(ref)
        criterion_full_scores[criterion_id_map[ref]] = float(
            source_rubrics[source_key]["criterion_index"][source_criterion_id]["full_score"]
        )

    family_payloads = []
    family_score_terms = []
    for family in families:
        if family["family_type"] == "sum":
            criterion_ids = [criterion_id_map[ref] for ref in family["members"]]
            family_full_score = sum(criterion_full_scores[criterion_id] for criterion_id in criterion_ids)
            family_payloads.append(
                {
                    "family_id": family["family_id"],
                    "title": family["title"],
                    "family_type": "sum",
                    "criterion_ids": criterion_ids,
                    "family_full_score": family_full_score,
                    "formula": _score_expr_for_ids(criterion_ids),
                }
            )
            family_score_terms.append(f"score({family['family_id']})")
            continue

        route_payloads = []
        route_ratio_terms = []
        route_full_scores = []
        for route in family["routes"]:
            criterion_ids = [criterion_id_map[ref] for ref in route["members"]]
            route_full_score = sum(criterion_full_scores[criterion_id] for criterion_id in criterion_ids)
            route_full_scores.append(route_full_score)
            ratio_formula = _ratio_expr_for_ids(criterion_ids, route_full_score)
            route_ratio_terms.append(ratio_formula)
            route_payloads.append(
                {
                    "route_id": route["route_id"],
                    "criterion_ids": criterion_ids,
                    "route_full_score": route_full_score,
                    "ratio_formula": ratio_formula,
                }
            )

        family_full_score = max(route_full_scores)
        family_payloads.append(
            {
                "family_id": family["family_id"],
                "title": family["title"],
                "family_type": "or_group",
                "family_full_score": family_full_score,
                "routes": route_payloads,
                "formula": f"{family_full_score:g} * max(" + ", ".join(route_ratio_terms) + ")",
            }
        )
        family_score_terms.append(f"score({family['family_id']})")

    raw_total_full_score = sum(float(item["family_full_score"]) for item in family_payloads)

    source_coverage_payload = []
    for item in coverage:
        source_key, source_criterion_id = _parse_ref(item["source_ref"])
        source_coverage_payload.append(
            {
                "source_key": source_key,
                "source_rubric_id": source_rubrics[source_key]["rubric_id"],
                "source_criterion_id": source_criterion_id,
                "decision": item["decision"],
                "family_id": item["family_id"],
                "route_id": item["route_id"],
                "mapped_criterion_ids": [criterion_id_map[ref] for ref in item["represented_by"]]
                if item["decision"] == "represented_by"
                else [criterion_id_map[item["source_ref"]]],
                "reason": item["reason"],
            }
        )

    selected_criteria_payload = []
    for ref in selected_refs:
        source_key, source_criterion_id = _parse_ref(ref)
        selected_criteria_payload.append(
            {
                "criterion_id": criterion_id_map[ref],
                "source_key": source_key,
                "source_rubric_id": source_rubrics[source_key]["rubric_id"],
                "source_criterion_id": source_criterion_id,
                "full_score": criterion_full_scores[criterion_id_map[ref]],
            }
        )

    return {
        "source_rubrics": [
            {
                "source_key": source_key,
                "source_rubric_id": payload["rubric_id"],
                "path": str(payload["path"]),
            }
            for source_key, payload in source_rubrics.items()
        ],
        "selected_criteria_order": selected_criteria_payload,
        "source_coverage": source_coverage_payload,
        "families": family_payloads,
        "raw_total_full_score": raw_total_full_score,
        "final_formula": "100 * (" + " + ".join(family_score_terms) + f") / {raw_total_full_score:g}",
    }


def build_outputs(
    *,
    rubric_specs: dict[str, Path],
    dotenv_path: Path,
    criterion_id_prefix: str,
    enable_audit: bool,
) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    source_rubrics = _load_source_rubrics(rubric_specs)
    draft_plan = _call_llm_for_plan(source_rubrics, dotenv_path)
    plan = _audit_llm_plan(source_rubrics, draft_plan, dotenv_path) if enable_audit else draft_plan
    selected_refs = _normalize_selected_order(plan, source_rubrics)
    families = _normalize_families(plan, source_rubrics)
    coverage = _normalize_source_coverage(plan, source_rubrics)
    coverage = _fill_missing_coverage_fields(coverage, families)
    selected_refs, families, coverage = _repair_plan_consistency(selected_refs, families, coverage)
    coverage = _fill_missing_coverage_fields(coverage, families)
    _validate_plan(source_rubrics, selected_refs, families, coverage)

    criterion_id_map = _build_criterion_id_map(selected_refs, criterion_id_prefix)
    aggregated_rubric = _clone_selected_criteria(source_rubrics, selected_refs, criterion_id_map)
    mapping_payload = _build_mapping_payload(source_rubrics, selected_refs, criterion_id_map, families, coverage)
    return aggregated_rubric, mapping_payload, plan


def _build_output_paths(output_dir: Path, output_prefix: str) -> tuple[Path, Path, Path]:
    output_dir = output_dir.resolve()
    return (
        output_dir / f"{output_prefix}.json",
        output_dir / f"{output_prefix}_mapping.json",
        output_dir / f"{output_prefix}_plan.json",
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Use an LLM to plan rubric aggregation structure, then generate a pure aggregated criteria file plus mapping/formula artifacts.",
        epilog=(
            "Example:\n"
            "  python scripts/build_aggregated_refined_rubric_with_llm.py "
            "runs/results/高教社杯2020C\n\n"
            "Or with explicit source rubrics:\n"
            "  python scripts/build_aggregated_refined_rubric_with_llm.py "
            "--rubric GEO=path/to/r1.json --rubric ROB=path/to/r2.json "
            "--output-dir path/to/out"
        ),
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "results_dir",
        nargs="?",
        help="Results directory to scan for refined_rubric.json files. Keeps the latest refined rubric per direction with round >= --min-round.",
    )
    parser.add_argument(
        "--rubric",
        action="append",
        help="Repeated source rubric spec. Accepts KEY=PATH or plain PATH (auto-labeled as R1, R2, ...).",
    )
    parser.add_argument(
        "--results-dir",
        dest="results_dir_option",
        help="Results directory to scan for refined_rubric.json files. Alternative to the positional results_dir argument.",
    )
    parser.add_argument(
        "--min-round",
        type=int,
        default=2,
        help="Minimum iteration round required when auto-discovering refined_rubric.json from a results directory. Default: 2.",
    )
    parser.add_argument("--dotenv", default=str(ROOT / ".env"))
    parser.add_argument(
        "--output-dir",
        help="Directory for generated aggregated outputs. Defaults to the provided results directory when using auto-discovery.",
    )
    parser.add_argument(
        "--output-prefix",
        default="aggregated_refined_rubric",
        help="Output filename prefix. Generates <prefix>.json, <prefix>_mapping.json, <prefix>_plan.json.",
    )
    parser.add_argument("--criterion-id-prefix", default="A")
    parser.add_argument(
        "--enable-audit",
        action="store_true",
        help="Run a second LLM audit/correction pass. Slower but stricter.",
    )
    args = parser.parse_args()

    auto_results_dir_raw = args.results_dir_option or args.results_dir
    if args.rubric and auto_results_dir_raw:
        raise ValueError("Use either --rubric inputs or a results directory, not both.")
    if not args.rubric and not auto_results_dir_raw:
        raise ValueError("Provide either --rubric inputs or a results directory path.")
    if args.min_round < 1:
        raise ValueError("--min-round must be at least 1.")

    rubric_specs: dict[str, Path] = {}
    if args.rubric:
        for index, raw in enumerate(args.rubric, start=1):
            key, path = _parse_rubric_arg(raw, auto_index=index)
            if key in rubric_specs:
                raise ValueError(f"Duplicate rubric key: {key}")
            rubric_specs[key] = path
    else:
        rubric_specs = _discover_rubrics_from_results_dir(Path(auto_results_dir_raw), args.min_round)
        if not rubric_specs:
            raise ValueError(
                f"No refined_rubric.json files with round >= {args.min_round} were found under {Path(auto_results_dir_raw).resolve()}."
            )

    if len(rubric_specs) < 2:
        raise ValueError("At least two eligible rubrics are required for aggregation.")

    if args.output_dir:
        output_dir = Path(args.output_dir).resolve()
    elif auto_results_dir_raw:
        output_dir = Path(auto_results_dir_raw).resolve()
    else:
        raise ValueError("--output-dir is required when using explicit --rubric inputs.")

    output_rubric, output_mapping, output_plan = _build_output_paths(
        output_dir,
        args.output_prefix,
    )

    aggregated_rubric, mapping_payload, plan = build_outputs(
        rubric_specs=rubric_specs,
        dotenv_path=Path(args.dotenv).resolve(),
        criterion_id_prefix=args.criterion_id_prefix,
        enable_audit=args.enable_audit,
    )

    _write_json(output_rubric, aggregated_rubric)
    _write_json(output_mapping, mapping_payload)
    _write_json(output_plan, plan)


if __name__ == "__main__":
    main()
