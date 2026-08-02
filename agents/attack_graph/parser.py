from pathlib import Path

import yaml
from pydantic import ValidationError

from models.attack_graph import AttackGraph


class GraphParseError(Exception):
    """Raised when an attack graph YAML is malformed or invalid."""

    pass


def load_attack_graph(file_path: str | Path) -> AttackGraph:
    """
    Reads a YAML file, validates it against the AttackGraph schema,
    and returns a strongly typed AttackGraph object.

    Raises:
        GraphParseError: If the file is not found, not valid YAML, or
        fails schema validation.
    """
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
    except FileNotFoundError:
        raise GraphParseError(f"Graph file not found: {file_path}")
    except yaml.YAMLError as e:
        raise GraphParseError(f"Invalid YAML syntax in {file_path}: {e}")

    try:
        return AttackGraph(**data)
    except ValidationError as e:
        # Provide a clear, meaningful error message wrapping the
        # Pydantic validation error
        raise GraphParseError(f"Graph validation failed for {file_path}:\n{e}")
