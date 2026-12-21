from fastapi.testclient import TestClient

from app.modules.connectors.registry import ACTIONS, REACTIONS

from ...helpers import auth_header, login, register


def _headers(client: TestClient) -> dict[str, str]:
    register(client, "alice@example.com")
    return auth_header(login(client, "alice@example.com"))


def test_actions_lists_every_action_of_the_registry(client: TestClient) -> None:
    response = client.get("/actions", headers=_headers(client))

    assert response.status_code == 200
    items = response.json()
    assert [item["key"] for item in items] == sorted(ACTIONS)
    timer = next(item for item in items if item["key"] == "timer.every")
    assert timer["service"] == "timer"
    assert timer["name"] == "Every"
    assert timer["description"]
    assert isinstance(timer["params_schema"], dict)
    assert timer["branches"] == ["out"]


def test_reactions_lists_every_reaction_of_the_registry(client: TestClient) -> None:
    response = client.get("/reactions", headers=_headers(client))

    assert response.status_code == 200
    items = response.json()
    assert [item["key"] for item in items] == sorted(REACTIONS)
    discord = next(item for item in items if item["key"] == "discord.post_message")
    assert discord["service"] == "discord"
    assert "content" in discord["params_schema"]["properties"]
    assert discord["branches"] == ["out"]
    condition = next(item for item in items if item["key"] == "logic.if")
    assert condition["branches"] == ["true", "false"]


def test_catalogue_needs_a_login(client: TestClient) -> None:
    assert client.get("/actions").status_code == 401
    assert client.get("/reactions").status_code == 401


def test_about_is_public_and_groups_the_registry_by_service(
    client: TestClient,
) -> None:
    response = client.get("/about.json")

    assert response.status_code == 200
    body = response.json()
    assert body["version"] == 1
    services = {service["name"]: service for service in body["services"]}
    assert set(services) == {"timer", "discord", "logic", "telegram"}
    assert services["timer"]["reactions"] == []
    assert services["discord"]["actions"] == []

    listed_actions = {a["key"] for s in services.values() for a in s["actions"]}
    listed_reactions = {r["key"] for s in services.values() for r in s["reactions"]}
    assert listed_actions == set(ACTIONS)
    assert listed_reactions == set(REACTIONS)
