"""Serialize parsed values into YAML-compatible text."""

import json


def yaml_scalar(value):
    """Format a scalar value as YAML."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if value is None:
        return "null"
    if isinstance(value, (int, float)):
        return str(value)
    return json.dumps(value, ensure_ascii=False)


def mapping_entry(key, value, indent):
    """Serialize a single dictionary entry."""
    pad = " " * indent
    if isinstance(value, dict):
        if not value:
            return [f"{pad}{key}: {{}}"]
        return [f"{pad}{key}:", to_yaml(value, indent + 2)]
    if isinstance(value, list):
        if not value:
            return [f"{pad}{key}: []"]
        return [f"{pad}{key}:", to_yaml(value, indent + 2)]
    return [f"{pad}{key}: {yaml_scalar(value)}"]


def write_mapping(value, indent):
    """Serialize dictionary entries."""
    lines = []
    for key, item in value.items():
        lines.extend(mapping_entry(key, item, indent))
    return "\n".join(lines) if lines else " " * indent + "{}"


def write_sequence(value, indent):
    """Serialize list items."""
    pad = " " * indent
    lines = []
    for item in value:
        if isinstance(item, (dict, list)):
            lines.extend([pad + "-", to_yaml(item, indent + 2)])
        else:
            lines.append(f"{pad}- {yaml_scalar(item)}")
    return "\n".join(lines)


def to_yaml(value, indent=0):
    """Convert nested Python values into YAML text."""
    if isinstance(value, dict):
        return write_mapping(value, indent)
    if isinstance(value, list):
        return write_sequence(value, indent)
    return " " * indent + yaml_scalar(value)
