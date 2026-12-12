"""Fill the placeholders of a REAction's `params` with the previous node's output.

The user writes placeholders in the texts of the JSON saved in the database:

    {"content": "New mail from {{previous.sender}}: {{previous.subject}}"}

Just before a REAction runs, they are replaced by the output of the previous node.

| Placeholder         | Replaced by                                        |
|---------------------|----------------------------------------------------|
| `{{previous.name}}` | the value of the field `name`                      |
| `{{previous_node}}` | the whole output, one `name: value` line per field |

Without a previous node, or when a field does not exist, the placeholder is
replaced by an empty text, so it never shows up in the message.
"""

import re
from typing import Any

# `{{previous_node}}`, or `{{previous.name}}` (the name is captured in group 1).
PLACEHOLDER = re.compile(r"\{\{\s*previous(?:_node|\.(\w+))\s*\}\}")


def output_to_text(previous: dict[str, Any]) -> str:
    """The whole output as text: one `name: value` line per field."""
    return "\n".join(f"{name}: {value}" for name, value in previous.items())


def fill_text(text: str, previous: dict[str, Any] | None) -> str:
    """Replace every placeholder of `text`."""
    previous = previous or {}

    def replacement(match: re.Match[str]) -> str:
        name = match.group(1)
        if name is None:  # {{previous_node}}
            return output_to_text(previous)
        return str(previous.get(name, ""))  # {{previous.name}}

    return PLACEHOLDER.sub(replacement, text)


def fill_params(value: Any, previous: dict[str, Any] | None) -> Any:
    """A copy of `value` (the `params`) with the placeholders of all its texts filled.

    Goes into dicts and lists (such as Discord `embeds`). Numbers, booleans and
    `None` are kept as they are.
    """
    if isinstance(value, str):
        return fill_text(value, previous)
    if isinstance(value, dict):
        return {key: fill_params(item, previous) for key, item in value.items()}
    if isinstance(value, list):
        return [fill_params(item, previous) for item in value]
    return value
