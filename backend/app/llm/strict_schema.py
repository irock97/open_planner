from copy import deepcopy
from typing import Any


def to_strict_json_schema(schema: dict[str, Any]) -> dict[str, Any]:
    strict_schema = deepcopy(schema)
    _make_strict(strict_schema)
    return strict_schema


def _make_strict(node: Any) -> None:
    if isinstance(node, list):
        for item in node:
            _make_strict(item)
        return

    if not isinstance(node, dict):
        return

    node.pop("default", None)

    properties = node.get("properties")
    if node.get("type") == "object" or isinstance(properties, dict):
        properties = properties or {}
        node["properties"] = properties
        node["additionalProperties"] = False
        node["required"] = list(properties)

    for value in node.values():
        _make_strict(value)
