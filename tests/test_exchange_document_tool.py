"""CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003.1: the model is served as one exchange document."""

import asyncio
import hashlib
import json

import pytest
from conftest import build_exchange_fixture
from fastmcp import Client
from scion_sdk.connector import build_server


def _read(monkeypatch, path):
    monkeypatch.setenv("ARCHI_MODEL_PATH", str(path))

    async def call():
        _, mcp = build_server("archimate_mcp", command_args=[])
        async with Client(mcp) as client:
            tool = next(
                t
                for t in await client.list_tools()
                if t.name == "archimate_read_exchange_document"
            )
            assert tool.annotations.readOnlyHint is True
            result = await client.call_tool("archimate_read_exchange_document", {})
            return json.loads(result.content[0].text)

    return asyncio.run(call())


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003.1")
def test_read_returns_document_and_stable_revision(tmp_path, monkeypatch):
    path = build_exchange_fixture(tmp_path / "model.archimate")
    before = path.read_bytes()

    first = _read(monkeypatch, path)
    second = _read(monkeypatch, path)

    assert set(first) == {"model_id", "revision", "document"}
    assert first == second
    assert (
        len(first["revision"]) == 64 and first["revision"] == first["revision"].lower()
    )
    assert first["revision"] == hashlib.sha256(first["document"].encode()).hexdigest()
    assert "Service A" in first["document"]
    assert path.read_bytes() == before
