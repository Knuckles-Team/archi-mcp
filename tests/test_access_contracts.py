"""CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R002: the competency reads are declared
as access contracts and each recorded response satisfies its contract."""

import asyncio
import json
from importlib import resources
from pathlib import Path

import pytest
from fastmcp import Client
from scion_sdk.access_contract import parse_access_contracts
from scion_sdk.connector import build_server

from archimate_mcp.api.api_client_archi import ArchiApi

ROOT = Path(__file__).resolve().parents[1]
ALL_CONTRACTS = parse_access_contracts(
    (ROOT / "archimate_mcp/ontology/access_contracts.ttl").read_text()
)
EXCHANGE = "model_exchange_document"
CONTRACTS = [c for c in ALL_CONTRACTS if c.entity != EXCHANGE]
ONTOLOGY = (
    resources.files("archimate_mcp").joinpath("ontology", "archimate.ttl").read_text()
)
CORE_NS = "https://knuckles-team.github.io/ontology/core#"
CONNECTOR_NS = "https://knuckles-team.github.io/ontology/connector/archimate#"


def _model(tmp_path):
    path = tmp_path / "model.archimate"
    api = ArchiApi(model_path=str(path), autoload=False)
    api.new_model("Fixture")
    crm = api.add_element("ApplicationComponent", "CRM")
    host = api.add_element("Node", "Database host")
    api.add_relationship("Serving", host, crm)
    api.save()
    return path


def _serve(operation):
    async def call():
        _, mcp = build_server("archimate_mcp", command_args=[])
        async with Client(mcp) as client:
            assert operation in {t.name for t in await client.list_tools()}
            result = await client.call_tool(operation, {})
            return json.loads(result.content[0].text)

    return asyncio.run(call())


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R002")
def test_competency_contracts_certified(tmp_path, monkeypatch):
    monkeypatch.setenv("ARCHI_MODEL_PATH", str(_model(tmp_path)))
    assert {c.entity for c in CONTRACTS} == {"element", "relationship"}
    for contract in CONTRACTS:
        assert contract.source_id == "archimate-mcp"
        assert contract.access_kind == "mcp_tool"
        assert contract.pagination == "none"
        assert contract.key_field == "id"
        if contract.class_iri.startswith(CONNECTOR_NS):
            local = contract.class_iri.removeprefix(CONNECTOR_NS)
            assert f"\n:{local} a owl:Class" in ONTOLOGY
        else:
            # A core class: referenced by its core IRI, never declared by the pack.
            assert contract.class_iri.startswith(CORE_NS)
        for prop, _field in contract.predicates:
            if prop.startswith(CONNECTOR_NS):
                name = prop.removeprefix(CONNECTOR_NS)
                assert f"\n:{name} a owl:" in ONTOLOGY, name
        recording = json.loads(
            (ROOT / f"tests/recordings/{contract.entity}.json").read_text()
        )
        assert recording
        for record in recording:
            assert contract.key_field in record
            assert all(field in record for _, field in contract.predicates)
        served = _serve(contract.operation)
        assert {frozenset(r) for r in served} == {frozenset(r) for r in recording}


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R002")
def test_contract_refuses_a_recording_missing_a_bound_field():
    (contract,) = [c for c in CONTRACTS if c.entity == "relationship"]
    record = {"id": "x", "type": "Serving", "source": "a"}
    assert not all(field in record for _, field in contract.predicates)


def _exchange_contract():
    (contract,) = [c for c in ALL_CONTRACTS if c.entity == EXCHANGE]
    return contract


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003")
@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003.2")
def test_exchange_document_contract_certified(tmp_path, monkeypatch):
    from conftest import build_exchange_fixture

    monkeypatch.setenv("ARCHI_MODEL_PATH", str(build_exchange_fixture(tmp_path / "m")))
    contract = _exchange_contract()
    assert contract.source_id == "archimate-mcp"
    assert contract.access_kind == "mcp_tool"
    assert contract.key_field == "model_id"
    assert contract.operation == "archimate_read_exchange_document"
    assert contract.class_iri == f"{CONNECTOR_NS}ArchimateModel"
    assert {field for _, field in contract.predicates} == {"revision", "document"}
    for prop, _field in contract.predicates:
        assert f"\n:{prop.removeprefix(CONNECTOR_NS)} a owl:" in ONTOLOGY
    served = _serve(contract.operation)
    assert contract.key_field in served
    assert all(field in served for _, field in contract.predicates)


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003.3")
def test_exchange_recording_validates():
    import hashlib
    import xml.etree.ElementTree as ET

    contract = _exchange_contract()
    recording = json.loads(
        (ROOT / "tests/recordings/model_exchange_document.json").read_text()
    )
    (record,) = recording
    assert contract.key_field in record
    assert all(field in record for _, field in contract.predicates)
    document = record["document"]
    assert record["revision"] == hashlib.sha256(document.encode()).hexdigest()
    types = [
        node.get("{http://www.w3.org/2001/XMLSchema-instance}type")
        for node in ET.fromstring(document).iter()
    ]
    assert types.count("ApplicationService") == 3
    assert types.count("ApplicationComponent") == 2
    assert types.count("BusinessProcess") == 1
    assert types.count("Capability") == 1
    assert types.count("Diagram") == 1
