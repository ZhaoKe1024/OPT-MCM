from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _next_non_whitespace_char(text: str, start: int) -> str:
    for index in range(start, len(text)):
        char = text[index]
        if not char.isspace():
            return char
    return ""


def repair_unescaped_quotes_in_json_strings(text: str) -> str:
    repaired: list[str] = []
    in_string = False
    escaping = False

    for index, char in enumerate(text):
        if not in_string:
            repaired.append(char)
            if char == '"':
                in_string = True
            continue

        if escaping:
            repaired.append(char)
            escaping = False
            continue

        if char == "\\":
            repaired.append(char)
            escaping = True
            continue

        if char == '"':
            next_char = _next_non_whitespace_char(text, index + 1)
            if next_char in {",", "}", "]", ":", ""}:
                repaired.append(char)
                in_string = False
            else:
                repaired.append('\\"')
            continue

        repaired.append(char)

    return "".join(repaired)


def load_json_with_repairs(path: str | Path) -> Any:
    json_path = Path(path)
    raw_text = json_path.read_text(encoding="utf-8")
    try:
        return json.loads(raw_text)
    except json.JSONDecodeError as original_error:
        repaired_text = repair_unescaped_quotes_in_json_strings(raw_text)
        try:
            parsed = json.loads(repaired_text)
        except json.JSONDecodeError:
            raise ValueError(f"Failed to parse JSON file: {json_path}") from original_error

        normalized_text = json.dumps(parsed, ensure_ascii=False, indent=2) + "\n"
        if normalized_text != raw_text:
            json_path.write_text(normalized_text, encoding="utf-8")
        return parsed


def read_json(path: str | Path) -> Any:
    return load_json_with_repairs(path)


def write_json(path: str | Path, payload: Any) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
