import asyncio
from unittest.mock import AsyncMock

import pytest

from app.modules.connectors import registry
from app.modules.connectors.discord import reactions
from app.modules.connectors.link_previous_to_next import fill_params, fill_text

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
