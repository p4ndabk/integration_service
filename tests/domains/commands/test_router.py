import uuid

from httpx import AsyncClient

ECHO_SCRIPT = "def handler(body):\n    return {'echo': body}"


async def test_create_and_run_command(client: AsyncClient) -> None:
    create = await client.post(
        "/api/v1/commands",
        json={
            "name": "echo",
            "script": ECHO_SCRIPT,
            "body": {"a": 1},
            "method": "get",
        },
    )
    assert create.status_code == 201
    command = create.json()
    assert command["id"]
    assert command["created_at"]
    assert command["updated_at"]

    run = await client.post(
        f"/api/v1/run/commands/{command['id']}", json={"hello": "world"}
    )
    assert run.status_code == 200
    assert run.json() == {"result": {"echo": {"hello": "world"}}}


async def test_create_invalid_script_returns_422(client: AsyncClient) -> None:
    resp = await client.post(
        "/api/v1/commands", json={"name": "bad", "script": "x = 1"}
    )

    assert resp.status_code == 422


async def test_run_validation_error_returns_422(client: AsyncClient) -> None:
    script = (
        "def handler(body):\n    raise ValidationError(\"campo 'cep' obrigatorio\")"
    )
    create = await client.post(
        "/api/v1/commands", json={"name": "cep", "script": script}
    )
    command_id = create.json()["id"]

    resp = await client.post(f"/api/v1/run/commands/{command_id}", json={})

    assert resp.status_code == 422
    assert "cep" in resp.json()["detail"]


async def test_run_require_helper_returns_422(client: AsyncClient) -> None:
    script = "def handler(body):\n    require(body, 'cep')\n    return body['cep']"
    create = await client.post(
        "/api/v1/commands", json={"name": "cep", "script": script}
    )
    command_id = create.json()["id"]

    resp = await client.post(f"/api/v1/run/commands/{command_id}", json={})

    assert resp.status_code == 422
    assert "cep" in resp.json()["detail"]


async def test_run_raw_keyerror_returns_500(client: AsyncClient) -> None:
    # KeyError "cru" (sem validacao explicita) e tratado como bug -> 500
    script = "def handler(body):\n    return body['cep']"
    create = await client.post(
        "/api/v1/commands", json={"name": "cep", "script": script}
    )
    command_id = create.json()["id"]

    resp = await client.post(f"/api/v1/run/commands/{command_id}", json={})

    assert resp.status_code == 500


async def test_run_unknown_command_returns_404(client: AsyncClient) -> None:
    resp = await client.post(f"/api/v1/run/commands/{uuid.uuid4()}", json={})

    assert resp.status_code == 404


async def test_history_and_restore(client: AsyncClient) -> None:
    v1_script = "def handler(body):\n    return 1"
    v2_script = "def handler(body):\n    return 2"

    create = await client.post(
        "/api/v1/commands", json={"name": "hist", "script": v1_script}
    )
    command_id = create.json()["id"]

    # segunda versão via update
    await client.patch(f"/api/v1/commands/{command_id}", json={"script": v2_script})

    versions = await client.get(f"/api/v1/commands/{command_id}/versions")
    assert versions.status_code == 200
    data = versions.json()
    assert [v["version"] for v in data] == [2, 1]  # mais recente primeiro
    assert data[0]["script"] == v2_script

    # volta para a v1
    v1_id = data[1]["id"]
    restore = await client.post(
        f"/api/v1/commands/{command_id}/versions/{v1_id}/restore"
    )
    assert restore.status_code == 200
    assert restore.json()["script"] == v1_script

    # a restauração gera uma nova versão (v3) com o conteúdo da v1
    versions_after = (
        await client.get(f"/api/v1/commands/{command_id}/versions")
    ).json()
    assert [v["version"] for v in versions_after] == [3, 2, 1]
    assert versions_after[0]["script"] == v1_script

    # comando atual reflete a restauração
    current = await client.get(f"/api/v1/commands/{command_id}")
    assert current.json()["script"] == v1_script


async def test_restore_unknown_version_returns_404(client: AsyncClient) -> None:
    create = await client.post(
        "/api/v1/commands", json={"name": "x", "script": ECHO_SCRIPT}
    )
    command_id = create.json()["id"]
    resp = await client.post(
        f"/api/v1/commands/{command_id}/versions/{uuid.uuid4()}/restore"
    )
    assert resp.status_code == 404


async def test_update_and_delete_command(client: AsyncClient) -> None:
    create = await client.post(
        "/api/v1/commands", json={"name": "echo", "script": ECHO_SCRIPT}
    )
    command_id = create.json()["id"]

    patch = await client.patch(
        f"/api/v1/commands/{command_id}", json={"name": "renamed"}
    )
    assert patch.status_code == 200
    assert patch.json()["name"] == "renamed"

    delete = await client.delete(f"/api/v1/commands/{command_id}")
    assert delete.status_code == 204

    get = await client.get(f"/api/v1/commands/{command_id}")
    assert get.status_code == 404
