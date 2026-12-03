"""CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003.4: element classes roll up to the engine ArchiMate terms."""

from importlib import resources
from pathlib import Path

import pytest
from rdflib import OWL, RDF, RDFS, Graph, URIRef

from archimate_mcp.api.archimate_model import ELEMENT_TYPES

ROOT = Path(__file__).resolve().parents[1]
CONNECTOR_NS = "https://knuckles-team.github.io/ontology/connector/archimate#"
CORE_NS = "https://knuckles-team.github.io/ontology/core#"
ELEMENT_ROOT = URIRef(CORE_NS + "ArchiMateElement")


def _pack() -> Graph:
    graph = Graph()
    graph.parse(ROOT / "archimate_mcp/ontology/archimate.ttl", format="turtle")
    return graph


def _engine_classes() -> set[str]:
    text = (
        resources.files("medulla").joinpath("ontology", "archimate-v1.ttl").read_text()
    )
    graph = Graph()
    graph.parse(data=text, format="turtle")
    return {
        str(s).removeprefix(CORE_NS)
        for s in graph.subjects(RDF.type, OWL.Class)
        if str(s).startswith(CORE_NS)
    }


def _ancestors(graph: Graph, cls: URIRef) -> set[URIRef]:
    return {a for a in graph.transitive_objects(cls, RDFS.subClassOf) if a != cls}


@pytest.mark.spec("CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003.4")
def test_element_classes_roll_up_to_engine_terms():
    graph = _pack()
    assert not list(graph.objects(None, OWL.imports))
    elements = [
        s
        for s in set(graph.subjects(RDFS.subClassOf, None))
        if isinstance(s, URIRef)
        and str(s).startswith(CONNECTOR_NS)
        and str(s).removeprefix(CONNECTOR_NS) in ELEMENT_TYPES
    ]
    declared = {str(s).removeprefix(CONNECTOR_NS) for s in elements}
    # Types the engine ontology owns are referenced, never redeclared in the pack.
    for name in set(ELEMENT_TYPES) - declared:
        assert not list(
            graph.triples((URIRef(CONNECTOR_NS + name), RDF.type, OWL.Class))
        )
    assert len(declared) > 40
    engine = _engine_classes()
    for cls in elements:
        engine_ancestors = {
            a for a in _ancestors(graph, cls) if str(a).startswith(CORE_NS)
        }
        assert ELEMENT_ROOT in engine_ancestors, f"{cls} is not an engine element"
        local = str(cls).removeprefix(CONNECTOR_NS)
        if local in engine:
            assert URIRef(CORE_NS + local) in set(
                graph.objects(cls, RDFS.subClassOf)
            ), f"{local} must subclass the engine class of the same type"
