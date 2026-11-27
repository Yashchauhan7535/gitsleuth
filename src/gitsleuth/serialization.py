import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from gitsleuth.models import RepositoryAnalysis


def normalize_json_value(value: object) -> Any:
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, dict):
        return {str(key): normalize_json_value(val) for key, val in value.items()}
    if isinstance(value, (list, tuple)):
        return [normalize_json_value(item) for item in value]
    return value


def analysis_to_dict(analysis: RepositoryAnalysis) -> dict[str, Any]:
    raw_dict = asdict(analysis)
    normalized = normalize_json_value(raw_dict)
    if isinstance(normalized, dict):
        return normalized
    return {}


def render_json_report(analysis: RepositoryAnalysis) -> str:
    return json.dumps(analysis_to_dict(analysis), indent=2) + "\n"


def write_json_report(analysis: RepositoryAnalysis, output_path: Path) -> Path:
    resolved = output_path.resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(render_json_report(analysis), encoding="utf-8")
    return resolved
