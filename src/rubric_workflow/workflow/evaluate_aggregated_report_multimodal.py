from __future__ import annotations

import argparse
import base64
import json
import os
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


# ---------------------------------------------------------------------------
# System prompt – same as the text-only version but signals image awareness
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a strict mathematical-modeling evaluator with multimodal visual understanding.

You will receive:
1. the original problem materials (text + images)
2. a shared problem analysis
3. one aggregated rubric whose criteria were selected from multiple original rubrics
4. one solution report (text + images)

Your job:
- score every provided criterion independently
- give concise Chinese reasons grounded in the provided texts AND images
- You can see embedded images (charts, plots, diagrams) – use visual evidence when available.

Hard requirements:
- Score every criterion listed in the rubric.
- Award each criterion a numeric score between 0 and its full_score.
- Reasons must be evidence-based, concise, and truthful.
- Do not invent formulas, experiments, or files not present in the context.
- Do not select routes and do not compute any final total score yourself. The program will aggregate scores later.
- Return only valid JSON.
"""


# ---------------------------------------------------------------------------
# Multimodal helpers (image encoding + markdown → OpenAI content array)
# ---------------------------------------------------------------------------

# Image markdown patterns to detect
IMAGE_PATTERNS = [
    "![](images/",
    "![](./images/",
    "![](../images/",
    "![](imgs/",
    "![](./imgs/",
    "![](../imgs/",
    "![](",
]

SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp"}

DEFAULT_SUPPORTED_TEXT_EXTENSIONS = {
    ".md",
    ".txt",
    ".json",
    ".csv",
    ".yaml",
    ".yml",
    ".py",
}


def encode_image(image_path: str) -> str:
    """Encode an image file to base64 string."""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def _get_image_mime_type(image_path: str) -> str:
    """Get MIME type based on file extension."""
    ext = Path(image_path).suffix.lower()
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".gif": "image/gif",
        ".webp": "image/webp",
        ".bmp": "image/bmp",
    }
    return mime_map.get(ext, "image/png")


def _extract_image_path_from_line(line: str) -> str | None:
    """Try to extract an image path from a markdown line.

    Supports patterns like:
      ![](images/chart.png)
      ![alt text](images/photo.jpg)
      ![](./imgs/fig1.png)
    """
    for pattern in IMAGE_PATTERNS:
        if pattern in line:
            try:
                start = line.find(pattern)
                paren_start = line.find("(", start)
                paren_end = line.find(")", paren_start)
                if paren_start != -1 and paren_end != -1:
                    return line[paren_start + 1 : paren_end].strip()
            except (ValueError, IndexError):
                pass
            # Try with the pattern itself
            try:
                idx = line.find(pattern)
                after_pattern = line[idx + len(pattern) :]
                # pattern already includes "(" – close paren
                end = after_pattern.find(")")
                if end != -1:
                    return after_pattern[:end].strip()
            except (ValueError, IndexError):
                pass
    # Fallback: generic `![...](path)` markdown image syntax
    if "![" in line and "](" in line:
        try:
            bracket_end = line.index("](")
            paren_start = bracket_end + 1  # points to '('
            paren_end = line.index(")", paren_start)
            return line[paren_start + 1 : paren_end].strip()
        except (ValueError, IndexError):
            pass
    return None


def _resolve_image_path(image_rel_path: str, base_dir: Path) -> Path | None:
    """Resolve an image path relative to the base directory.

    Tries multiple resolution strategies in order:
      1. base_dir / rel_path
      2. base_dir.parent / rel_path
      3. For paths starting with '.' or '..', resolve against base_dir
    """
    candidates: list[Path] = [
        base_dir / image_rel_path,
        base_dir.parent / image_rel_path,
    ]
    # If the path is already absolute
    abs_path = Path(image_rel_path)
    if abs_path.is_absolute():
        candidates.insert(0, abs_path)

    for candidate in candidates:
        if candidate.exists():
            return candidate.resolve()
    return None


def _is_image_path(path_str: str) -> bool:
    """Check if a path string points to an image file based on extension."""
    return Path(path_str).suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS


def build_multimodal_content(
    markdown_text: str,
    base_dir: str | Path,
    *,
    section_label: str = "",
) -> list[dict[str, Any]]:
    """Convert markdown text with embedded image references into an OpenAI-compatible
    multimodal content array.

    This mirrors the pattern from MathModelMultiAgentWorkflow/node.py lines 83–101:
      – iterate line-by-line
      – when an image reference `![](images/...)` is found, encode the image
      – append the following line as caption together with the image

    Args:
        markdown_text: The full markdown content.
        base_dir: Directory used to resolve relative image paths.
        section_label: Optional header text prepended to the content.

    Returns:
        A list of {"type": "text", "text": ...} and {"type": "image_url", ...} dicts.
    """
    content_parts: list[dict[str, Any]] = []

    if section_label:
        content_parts.append({"type": "text", "text": section_label})

    lines = markdown_text.split("\n")
    base_dir = Path(base_dir)

    pending_image_base64: str | None = None
    pending_image_mime: str | None = None
    pending_image_path: str | None = None

    text_buffer: list[str] = []

    def _flush_text() -> None:
        nonlocal text_buffer
        if text_buffer:
            content_parts.append({"type": "text", "text": "\n".join(text_buffer) + "\n"})
            text_buffer = []

    for line in lines:
        # Check if this line contains an image reference
        image_rel_path = _extract_image_path_from_line(line)

        if image_rel_path and _is_image_path(image_rel_path):
            _flush_text()
            # Resolve and encode the image
            resolved = _resolve_image_path(image_rel_path, base_dir)
            if resolved is not None:
                pending_image_base64 = encode_image(str(resolved))
                pending_image_mime = _get_image_mime_type(str(resolved))
                pending_image_path = str(resolved)
            else:
                # Image not found – keep the line as text instead
                print(
                    f"[multimodal] Warning: image not found: {image_rel_path} "
                    f"(base_dir={base_dir}), keeping as text."
                )
                text_buffer.append(line)
            continue  # the image markdown line itself is not added as text

        # If there is a pending image from the previous line, pair it with this line
        if pending_image_base64 is not None:
            # Add current line as caption/context text
            if line.strip():
                content_parts.append({"type": "text", "text": line + "\n"})
            # Add the image
            content_parts.append(
                {
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:{pending_image_mime};base64,{pending_image_base64}",
                    },
                }
            )
            pending_image_base64 = None
            pending_image_mime = None
            pending_image_path = None
        else:
            # Normal text line – accumulate in buffer
            text_buffer.append(line)

    # Handle image that appears on the last line (no following caption)
    if pending_image_base64 is not None:
        content_parts.append(
            {
                "type": "image_url",
                "image_url": {
                    "url": f"data:{pending_image_mime};base64,{pending_image_base64}",
                },
            }
        )

    _flush_text()
    return content_parts


def content_has_images(content: list[dict[str, Any]]) -> bool:
    """Return True if the multimodal content array contains at least one image."""
    return any(item.get("type") == "image_url" for item in content)


# ---------------------------------------------------------------------------
# Below are ALL the original helper functions from evaluate_aggregated_report.py,
# preserved exactly as-is to keep the scoring/validation logic identical.
# ---------------------------------------------------------------------------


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


def _load_source_rubric_totals(mapping: dict[str, Any]) -> tuple[dict[str, float], dict[str, str], dict[str, dict[str, dict[str, Any]]]]:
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
        rubric_path = Path(raw_path).resolve()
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
            "Each scored item must include criterion_id, awarded_score, and reason.",
            "Reasons must be Chinese and concise, usually 1-3 sentences.",
            "Use only evidence from the provided problem materials, problem analysis, rubric, and report.",
            "Do not output markdown. Return JSON only.",
        ],
        "output_schema": {
            "scored_items": [
                {
                    "criterion_id": "string",
                    "awarded_score": "number",
                    "reason": "string",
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


def _build_multimodal_user_content(
    *,
    problem_id: str,
    problem_multimodal: list[dict[str, Any]],
    problem_analysis_text: str,
    selected_items: list[dict[str, Any]],
    report_multimodal: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Build the user message content array for a multimodal LLM call.

    This mirrors _build_prompt_payload but produces an OpenAI-compatible
    multimodal content list (text + images) instead of a pure-JSON string.
    """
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

    content: list[dict[str, Any]] = []

    # --- Task header ---
    content.append(
        {
            "type": "text",
            "text": json.dumps(
                {
                    "task": "Evaluate one solution report using all selected criteria from an aggregated rubric.",
                    "problem_id": problem_id,
                    "instructions": [
                        "Score every criterion independently.",
                        "Each scored item must include criterion_id, awarded_score, and reason.",
                        "Reasons must be Chinese and concise, usually 1-3 sentences.",
                        "Use only evidence from ALL provided materials – text AND images.",
                        "You can see embedded images (charts, plots, diagrams) – inspect them.",
                        "Do not output markdown. Return JSON only.",
                    ],
                    "output_schema": {
                        "scored_items": [
                            {
                                "criterion_id": "string",
                                "awarded_score": "number",
                                "reason": "string",
                            }
                        ]
                    },
                },
                ensure_ascii=False,
                indent=2,
            ),
        }
    )

    # --- Problem materials (multimodal) ---
    content.append({"type": "text", "text": "\n\n## 问题材料 (Problem Materials)\n\n"})
    content.extend(problem_multimodal)

    # --- Problem analysis (text only) ---
    content.append({"type": "text", "text": "\n\n## 问题分析 (Problem Analysis)\n\n" + problem_analysis_text})

    # --- Rubric (structured JSON as text) ---
    content.append(
        {
            "type": "text",
            "text": "\n\n## 评测量规 (Aggregated Selected Rubric)\n\n"
            + json.dumps(rubric_payload, ensure_ascii=False, indent=2),
        }
    )

    # --- Solution report (multimodal) ---
    content.append({"type": "text", "text": "\n\n## 参赛报告 (Solution Report)\n\n"})
    content.extend(report_multimodal)

    return content


def _call_multimodal_llm(
    *,
    model: str,
    base_url: str,
    api_key: str,
    system_prompt: str,
    user_content: list[dict[str, Any]],
    temperature: float,
    timeout: int,
    max_retries: int,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Call a multimodal LLM (e.g. qwen3-vl-plus, gpt-4o) and return (parsed_JSON, token_usage).

    Uses the openai SDK which naturally handles multimodal content arrays.
    Falls back gracefully if ``response_format`` is not supported by the model.

    Returns:
        (response_dict, usage_dict) where usage_dict has keys:
          - prompt_tokens
          - completion_tokens
          - total_tokens
    """
    from openai import OpenAI

    client = OpenAI(api_key=api_key, base_url=base_url)

    def _extract_usage(completion) -> dict[str, int]:
        """Safely extract token usage from a completion response."""
        if hasattr(completion, "usage") and completion.usage is not None:
            return {
                "prompt_tokens": getattr(completion.usage, "prompt_tokens", 0) or 0,
                "completion_tokens": getattr(completion.usage, "completion_tokens", 0) or 0,
                "total_tokens": getattr(completion.usage, "total_tokens", 0) or 0,
            }
        return {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    last_error: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            # Try with response_format first (supported by gpt-4o and newer models)
            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=temperature,
                response_format={"type": "json_object"},
                timeout=timeout,
            )
            raw_text = completion.choices[0].message.content
            usage = _extract_usage(completion)
            parsed = json.loads(raw_text)
            if not isinstance(parsed, dict):
                raise LLMClientError("Multimodal LLM response JSON must be an object.")
            return parsed, usage

        except Exception as exc:
            # If response_format failed, retry without it
            if "response_format" in str(exc) or "json_object" in str(exc):
                try:
                    completion = client.chat.completions.create(
                        model=model,
                        messages=[
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_content},
                        ],
                        temperature=temperature,
                        timeout=timeout,
                    )
                    raw_text = completion.choices[0].message.content

                    # Try to extract JSON from markdown code blocks if present
                    if "```json" in raw_text:
                        raw_text = raw_text.split("```json")[1].split("```")[0]
                    elif "```" in raw_text:
                        raw_text = raw_text.split("```")[1].split("```")[0]

                    usage = _extract_usage(completion)
                    parsed = json.loads(raw_text)
                    if not isinstance(parsed, dict):
                        raise LLMClientError("Multimodal LLM response JSON must be an object.")
                    return parsed, usage
                except Exception as fallback_exc:
                    last_error = fallback_exc
            else:
                last_error = exc

            if attempt >= max_retries:
                break
            import time

            time.sleep(min(2**attempt, 4))

    raise LLMClientError(f"Multimodal LLM request failed after retries: {last_error}") from last_error


# ---------------------------------------------------------------------------
# Response validation (unchanged from original)
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# main() – multimodal entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate one report with aggregated rubric (multimodal version). "
        "Supports visual understanding of images embedded in markdown files "
        "via multimodal LLMs such as qwen3-vl-plus or gpt-4o."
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

    # --- LLM args (for the text-only path) ---
    parser.add_argument("--model", default=None)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--temperature", type=float, default=0.3)
    parser.add_argument("--max-retries", type=int, default=3)

    # --- Multimodal-specific args ---
    parser.add_argument(
        "--multimodal",
        action="store_true",
        default=False,
        help="Enable multimodal evaluation (process images in markdown).",
    )
    parser.add_argument(
        "--vision-model",
        default="qwen3-vl-plus",
        help="Model name for multimodal LLM (default: qwen3-vl-plus).",
    )
    parser.add_argument(
        "--vision-base-url",
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        help="Base URL for multimodal LLM API.",
    )
    parser.add_argument(
        "--vision-api-key",
        default=None,
        help="API key for multimodal LLM. Falls back to --api-key if not set.",
    )
    parser.add_argument(
        "--vision-provider",
        default=None,
        help="Provider key in llm-config-json for vision model config.",
    )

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

    # --- Read text content (always needed for fallback and rubric processing) ---
    report_text = _read_path_text(report_path, label="report")
    problem_text = _read_path_text(Path(args.problem_path), label="problem materials")
    problem_analysis_text = _read_path_text(Path(args.problem_analysis), label="problem analysis")
    rubric_entries = _normalize_rubric(_read_json(rubric_path), rubric_path)
    mapping = _read_json(rubric_mapping_path)
    if not isinstance(mapping, dict):
        raise ValueError(f"Rubric mapping root must be an object: {rubric_mapping_path}")
    _validate_mapping_structure(mapping, rubric_entries, rubric_mapping_path)

    selected_items, selected_index = _build_selected_items(rubric_entries, mapping)
    source_totals, source_paths, source_indexes = _load_source_rubric_totals(mapping)
    _validate_selected_against_sources(selected_items, source_totals, source_indexes)

    # --- Determine multimodal vs text-only path ---
    use_multimodal = args.multimodal

    if use_multimodal:
        # Resolve vision model config
        vision_model = args.vision_model
        vision_base_url = args.vision_base_url
        vision_api_key = args.vision_api_key or args.api_key

        if args.vision_provider and args.llm_config_json:
            vision_config = _load_llm_config_from_provider(
                Path(args.llm_config_json).resolve(),
                args.vision_provider,
                timeout=args.timeout,
                temperature=args.temperature,
                max_retries=args.max_retries,
            )
            vision_model = vision_config.llm.model or vision_model
            vision_base_url = vision_config.llm.base_url or vision_base_url
            vision_api_key = vision_config.llm.api_key or vision_api_key

        if not vision_api_key:
            raise ValueError(
                "Vision API key is required for multimodal evaluation. "
                "Provide --vision-api-key, --api-key, or configure via --llm-config-json + --vision-provider."
            )

        # Determine base directories for resolving relative image paths
        problem_base_dir = Path(args.problem_path).resolve()
        if problem_base_dir.is_file():
            problem_base_dir = problem_base_dir.parent
        report_base_dir = report_path
        if report_base_dir.is_file():
            report_base_dir = report_base_dir.parent

        print(f"[multimodal] Building multimodal content for problem: {args.problem_path}")
        problem_multimodal = build_multimodal_content(
            problem_text,
            base_dir=problem_base_dir,
            section_label="",
        )

        print(f"[multimodal] Building multimodal content for report: {args.report}")
        report_multimodal = build_multimodal_content(
            report_text,
            base_dir=report_base_dir,
            section_label="",
        )

        has_images = content_has_images(problem_multimodal) or content_has_images(report_multimodal)
        print(
            f"[multimodal] Images detected: "
            f"problem={content_has_images(problem_multimodal)}, "
            f"report={content_has_images(report_multimodal)}"
        )

        # Build multimodal user content
        user_content = _build_multimodal_user_content(
            problem_id=problem_id,
            problem_multimodal=problem_multimodal,
            problem_analysis_text=problem_analysis_text,
            selected_items=selected_items,
            report_multimodal=report_multimodal,
        )

        # Dump the multimodal prompt for debugging
        prompt_dump_path = output_dir / f"{output_stem}_multimodal_prompt.json"
        # Serialize without base64 blobs for readability (keep image metadata only)
        debug_content = []
        for item in user_content:
            if item.get("type") == "image_url":
                debug_content.append(
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": item["image_url"]["url"][:80] + "... (base64 truncated)"
                        },
                    }
                )
            else:
                debug_content.append(item)
        write_json(prompt_dump_path, {"messages": debug_content})
        print(f"[multimodal] Prompt dump (text only): {prompt_dump_path}")

        # Call multimodal LLM
        print(f"[multimodal] Calling vision model: {vision_model} at {vision_base_url}")
        response, token_usage = _call_multimodal_llm(
            model=vision_model,
            base_url=vision_base_url,
            api_key=vision_api_key,
            system_prompt=SYSTEM_PROMPT,
            user_content=user_content,
            temperature=args.temperature,
            timeout=args.timeout,
            max_retries=args.max_retries,
        )
        print(
            f"[multimodal] Token usage – prompt: {token_usage['prompt_tokens']}, "
            f"completion: {token_usage['completion_tokens']}, "
            f"total: {token_usage['total_tokens']}"
        )
    else:
        # --- Original text-only path (unchanged) ---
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
        token_usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}

    # --- From here on: identical scoring / validation / output logic ---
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
        "evaluation_mode": "multimodal" if use_multimodal else "text_only",
        "token_usage": token_usage,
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
