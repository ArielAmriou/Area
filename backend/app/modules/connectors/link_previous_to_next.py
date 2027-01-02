"""Fill the placeholders of a REAction's `params` with the output of earlier nodes.

The user writes placeholders in the texts of the JSON saved in the database:

    {"content": "New mail from {{trigger.sender}}: {{previous.subject}}"}

Just before a REAction runs, they are replaced by the data of the run:

| Placeholder             | Replaced by                                                |
|-------------------------|------------------------------------------------------------|
| `{{previous.name}}`     | the field `name` of the parent node's output               |
| `{{previous_node}}`     | the parent node's whole output, one `name: value` per line |
| `{{trigger.name}}`      | the field `name` of the event that started the run         |
| `{{nodes.<ref>.name}}`  | the field `name` of the output of the node `<ref>`, which  |
|                         | must be before this one in the tree (ADR-0015)             |

When there is no such data, or the field does not exist, the placeholder is
replaced by an empty text, so it never shows up in the message. A value put in
by a placeholder is not scanned again.
"""

import re
from collections.abc import Mapping
from typing import Any

PLACEHOLDER = re.compile(
    r"\{\{\s*(?:"
    r"previous_node"
    r"|previous\.(?P<previous>\w+)"
    r"|trigger\.(?P<trigger>\w+)"
    r"|nodes\.(?P<ref>[A-Za-z0-9_-]+)\.(?P<field>\w+)"
    r")\s*\}\}"
)


def output_to_text(previous: dict[str, Any]) -> str:
    """The whole output as text: one `name: value` line per field."""
    return "\n".join(f"{name}: {value}" for name, value in previous.items())


def fill_text(
    text: str,
    previous: dict[str, Any] | None,
    *,
    trigger: dict[str, Any] | None = None,
    nodes: Mapping[str, dict[str, Any]] | None = None,
) -> str:
    """Replace every placeholder of `text`.

    `previous` is the parent's output, `trigger` the event of the run, and
    `nodes` the outputs of the nodes before this one, by ref.
    """

    def replacement(match: re.Match[str]) -> str:
        if name := match["previous"]:
            return str((previous or {}).get(name, ""))
        if name := match["trigger"]:
            return str((trigger or {}).get(name, ""))
        if ref := match["ref"]:
            return str((nodes or {}).get(ref, {}).get(match["field"], ""))
        return output_to_text(previous or {})  # {{previous_node}}

    return PLACEHOLDER.sub(replacement, text)


def fill_params(
    value: Any,
    previous: dict[str, Any] | None,
    *,
    trigger: dict[str, Any] | None = None,
    nodes: Mapping[str, dict[str, Any]] | None = None,
) -> Any:
    """A copy of `value` (the `params`) with the placeholders of all its texts filled.

    Goes into dicts and lists (such as Discord `embeds`). Numbers, booleans and
    `None` are kept as they are.
    """
    if isinstance(value, str):
        return fill_text(value, previous, trigger=trigger, nodes=nodes)
    if isinstance(value, dict):
        return {
            key: fill_params(item, previous, trigger=trigger, nodes=nodes)
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [
            fill_params(item, previous, trigger=trigger, nodes=nodes) for item in value
        ]
    return value


def referenced_nodes(value: Any) -> set[str]:
    """The refs named by `{{nodes.<ref>.name}}` placeholders anywhere in `value`."""
    if isinstance(value, str):
        return {match["ref"] for match in PLACEHOLDER.finditer(value) if match["ref"]}
    if isinstance(value, dict):
        return set().union(*(referenced_nodes(item) for item in value.values()))
    if isinstance(value, list):
        return set().union(*(referenced_nodes(item) for item in value))
    return set()
