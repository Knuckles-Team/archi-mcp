"""CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R004: a released exchange document replaces the model once."""

import asyncio
import hashlib
import json

import pytest
from conftest import build_exchange_fixture
from fastmcp import Client
from scion_sdk.connector import build_server
from scion_sdk.writeback_sinks import core, runner
from scion_sdk.writeback_sinks.release import ReleasedChangeSet, fetch_release

from archimate_mcp.api.api_client_archi import ArchiApi
from archimate_mcp.exchange_document import file_revision, render_exchange_document
from archimate_mcp.writeback_sink import (
    CHANGE_SET_NOT_RELEASED,
    MODEL_REVISION_CONFLICT,
    PAYLOAD_DIGEST_MISMATCH,
    ExchangeImportRefused,
    ExchangeImportSink,
    register_exchange_import_sink,
)

QUEUE = "changeset:q-1"


class _Transport:
    """Answers the engine release operation for one approved queue."""

    async def log(self, op):
        queue = op["computation"]["queue_id"]
        return {
            "result": "released",
            "change_set": {
                "change_set_id": f"changeset:{queue}",
                "proposals": [],
                "approvals": [{"principal": "approver"}],
            },
        }


def _release():
    return asyncio.run(fetch_release(_Transport(), QUEUE, tenant_id="local"))


def _proposal(path, **overrides):
    """A new document built from the stored model plus one extra element."""
    scratch = path.parent / "scratch" / "proposal.archimate"
    scratch.parent.mkdir(exist_ok=True)
    scratch.write_bytes(path.read_bytes())
    api = ArchiApi(model_path=str(scratch))
    api.add_element("Node", "Imported node")
    document, revision = render_exchange_document(api.model)
    proposal = {
        "document": document,
        "digest": hashlib.sha256(document.encode()).hexdigest(),
        "base_revision": file_revision(str(path)),
    }
    proposal.update(overrides)
    return proposal, revision


@pytest.fixture
def model(tmp_path):
    path = build_exchange_fixture(tmp_path / "model.archimate")
    return path


@pytest.fixture
def sink_runtime(monkeypatch, tmp_path):
    register_exchange_import_sink()
    monkeypatch.setattr(runner, "setting", lambda k, d=None, cast=None: True)
    monkeypatch.setattr(
        "scion_sdk.writeback_sinks.governed.ledger_root", lambda: tmp_path / "ledger"
    )
    yield
    core._SINKS.pop(ExchangeImportSink.domain, None)


def _run_released(model, proposal):
    return asyncio.run(
        runner.run_released_writeback(
            _Transport(),
            ExchangeImportSink.domain,
            tenant_id="local",
            change_set_id=QUEUE,
            proposal=proposal,
            model_path=str(model),
        )
    )


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R004")
@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R004.1")
def test_released_document_replaces_model_once(model, sink_runtime):
    proposal, revision = _proposal(model)
    before = file_revision(str(model))

    manifest = _run_released(model, proposal)

    assert manifest["status"] == "completed", manifest
    assert manifest["proposals"] == [{"op": "replace_model", "revision": revision}]
    assert file_revision(str(model)) == revision != before
    assert not list(model.parent.glob("*.import"))

    again = _run_released(model, proposal)
    assert again["status"] == "error"
    assert MODEL_REVISION_CONFLICT in again["error"]
    assert file_revision(str(model)) == revision


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R004.2")
def test_stale_base_revision_refuses_and_keeps_model(model):
    proposal, _ = _proposal(model, base_revision="0" * 64)
    sink = ExchangeImportSink()
    original = model.read_bytes()

    with pytest.raises(ExchangeImportRefused) as stale:
        sink.execute(_release(), proposal, str(model))
    assert stale.value.code == MODEL_REVISION_CONFLICT

    with pytest.raises(ExchangeImportRefused) as unreleased:
        sink.execute(None, proposal, str(model))
    assert unreleased.value.code == CHANGE_SET_NOT_RELEASED

    tampered = {**proposal, "document": proposal["document"] + " "}
    with pytest.raises(ExchangeImportRefused) as digest:
        sink.execute(_release(), tampered, str(model))
    assert digest.value.code == PAYLOAD_DIGEST_MISMATCH

    assert model.read_bytes() == original
    assert not list(model.parent.glob("*.import"))
    assert isinstance(_release(), ReleasedChangeSet)


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R004.3")
def test_registered_sink_round_trips_revision(model, sink_runtime, monkeypatch):
    from scion_sdk.connector_hooks import RegistrationContext  # noqa: F401

    import archimate_mcp

    assert register_exchange_import_sink in archimate_mcp.connector.extra_registrations
    core._SINKS.pop(ExchangeImportSink.domain, None)
    register_exchange_import_sink()
    assert core.get_sink(ExchangeImportSink.domain) is not None

    proposal, _ = _proposal(model)
    digest = proposal["digest"]
    manifest = _run_released(model, proposal)
    assert manifest["status"] == "completed", manifest

    monkeypatch.setenv("ARCHI_MODEL_PATH", str(model))

    async def read():
        _, mcp = build_server("archimate_mcp", command_args=[])
        async with Client(mcp) as client:
            result = await client.call_tool("archimate_read_exchange_document", {})
            return json.loads(result.content[0].text)

    served = asyncio.run(read())
    assert served["revision"] == digest
