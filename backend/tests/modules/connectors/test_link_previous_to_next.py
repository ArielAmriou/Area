import asyncio
from unittest.mock import AsyncMock

import pytest

from app.modules.connectors import registry
from app.modules.connectors.discord import reactions
from app.modules.connectors.link_previous_to_next import (
    fill_params,
    fill_text,
    referenced_nodes,
)

MAIL = {"subject": "Facture", "sender": "paul@exemple.fr"}


def test_field_placeholder() -> None:
    text = "De {{previous.sender}} : {{previous.subject}}"
    assert fill_text(text, MAIL) == "De paul@exemple.fr : Facture"


def test_whole_output_placeholder() -> None:
    result = fill_text("Mail ! {{previous_node}}", MAIL)
    assert result == "Mail ! subject: Facture\nsender: paul@exemple.fr"


def test_spaces_inside_braces_are_accepted() -> None:
    assert fill_text("{{ previous.subject }}", MAIL) == "Facture"


def test_no_previous_node_gives_empty_text() -> None:
    assert fill_text("a{{previous_node}}b{{previous.x}}c", None) == "abc"


def test_missing_field_gives_empty_text() -> None:
    assert fill_text("[{{previous.nope}}]", MAIL) == "[]"


def test_text_without_placeholder_is_unchanged() -> None:
    assert fill_text("Bonjour {x}", MAIL) == "Bonjour {x}"


def test_value_that_looks_like_a_placeholder_is_not_filled_again() -> None:
    previous = {"subject": "{{previous.sender}}", "sender": "paul"}
    assert fill_text("{{previous.subject}}", previous) == "{{previous.sender}}"


def test_params_are_filled_inside_lists_and_dicts_without_being_changed() -> None:
    params = {
        "content": "{{previous.subject}}",
        "embeds": [{"title": "{{previous.sender}}", "color": 5}],
        "flag": True,
    }
    assert fill_params(params, MAIL) == {
        "content": "Facture",
        "embeds": [{"title": "paul@exemple.fr", "color": 5}],
        "flag": True,
    }
    assert params["content"] == "{{previous.subject}}"


def test_run_reaction_fills_the_params_before_calling_the_function(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    send = AsyncMock()
    monkeypatch.setattr(reactions, "post_message", send)

    asyncio.run(
        registry.run_reaction(
            "discord.post_message",
            {"content": "Mail de {{previous.sender}}"},
            user_id=1,
            previous_node=MAIL,
        )
    )

    assert send.await_args is not None
    assert send.await_args.args[1].content == "Mail de paul@exemple.fr"


EVENT = {"minute": 37, "sender": "paul"}
NODES = {"n1": {"category": "invoice"}, "ai-2": {"summary": "Pay by Friday"}}


def test_trigger_placeholder() -> None:
    assert fill_text(
        "At {{trigger.minute}} from {{ trigger.sender }}", None, trigger=EVENT
    ) == ("At 37 from paul")


def test_node_placeholder_reads_the_output_of_that_node() -> None:
    text = "{{nodes.n1.category}}: {{nodes.ai-2.summary}}"
    assert fill_text(text, None, nodes=NODES) == "invoice: Pay by Friday"


@pytest.mark.parametrize(
    "text",
    ["[{{trigger.nope}}]", "[{{nodes.n1.nope}}]", "[{{nodes.unknown.category}}]"],
)
def test_missing_trigger_or_node_data_gives_empty_text(text: str) -> None:
    assert fill_text(text, None, trigger=EVENT, nodes=NODES) == "[]"


def test_without_context_the_new_placeholders_give_empty_text() -> None:
    assert fill_text("[{{trigger.minute}}{{nodes.n1.category}}]", MAIL) == "[]"


def test_all_placeholders_mix_in_one_params() -> None:
    params = {
        "content": "{{previous.subject}} {{trigger.minute}}",
        "embeds": [{"t": "{{nodes.n1.category}}"}],
    }
    assert fill_params(params, MAIL, trigger=EVENT, nodes=NODES) == {
        "content": "Facture 37",
        "embeds": [{"t": "invoice"}],
    }


def test_referenced_nodes_finds_every_node_ref() -> None:
    params = {
        "content": "{{nodes.a.x}} {{ nodes.b-2.y }} {{previous.z}} {{trigger.w}}",
        "embeds": [{"title": "{{nodes.c.x}}", "n": 3}],
    }
    assert referenced_nodes(params) == {"a", "b-2", "c"}
    assert referenced_nodes({"content": "no placeholder"}) == set()


def test_run_reaction_fills_trigger_and_node_placeholders(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    send = AsyncMock()
    monkeypatch.setattr(reactions, "post_message", send)

    asyncio.run(
        registry.run_reaction(
            "discord.post_message",
            {"content": "{{trigger.sender}}: {{nodes.n1.category}}"},
            user_id=1,
            trigger=EVENT,
            nodes=NODES,
        )
    )

    assert send.await_args is not None
    assert send.await_args.args[1].content == "paul: invoice"
