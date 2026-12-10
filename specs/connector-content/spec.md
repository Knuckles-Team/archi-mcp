# CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT — The connector serves its packaged content

Part: conn.business.archimate-mcp — archimate-mcp

Owner: archimate-mcp. Cross-repo IDs: `SCION-CONNECTOR-CONTROL-R071`, `SCION-CONNECTOR-CONTROL-R073`.

## Purpose and user stories

The `archimate-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

## Why a new spec

The specs of this repository were read; none owns this capability. This spec states it for this connector only.

## Scope and interfaces

In scope: the rows of [requirements.md](requirements.md). Out of scope: the SDK modules and the engine, which own the shared capabilities.

## User Scenarios & Testing

### User Story 1 - The connector serves its packaged content (Priority: P1)

The `archimate-mcp` server serves its packaged skills, prompts and ontology to any client, with no wiring of its own.

**Acceptance Scenarios**:

1. **Given** the connector is configured, **When** the behaviour of row `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R001` (default content) is exercised, **Then** `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt.
2. **Given** the connector is configured, **When** the behaviour of row `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R002` (declare access contracts for the competency reads of archimate-mcp) is exercised, **Then** declare access contracts for the competency reads of archimate-mcp.

### User Story 2 - The engine syncs this system as a federated secondary (Priority: P2)

The engine reads this system's documents or records through the connector and sends governed changes back.

**Acceptance Scenarios**:

1. **Given** the connector is configured, **When** the behaviour of row `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003` is exercised, **Then** its rollup test passes.
2. **Given** the connector is configured, **When** the behaviour of row `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R004` is exercised, **Then** its rollup test passes.
5. **Given** the connector is configured, **When** the behaviour of row `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R005` (pack extends only the core ontology) is exercised, **Then** no core class or property is redeclared and no retired IRI base remains. Test: `tests/test_pack_extends_core.py::test_pack_declares_no_core_term`.

### Edge Cases

- If `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R001` is not met, its proving test fails: default content.
- If `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R002` is not met, its proving test fails: declare access contracts for the competency reads of archimate-mcp.
- If `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R005` is not met, its proving test fails: pack extends only the core ontology.

## Requirements

- **FR-001**: Default content. Rows: `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R001`.
- **FR-002**: Declare access contracts for the competency reads of archimate-mcp. Rows: `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R002`.
- **FR-003**: The model exchange document as a federated pack source. Rows: `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R003`.
- **FR-004**: Governed import sink for exchange documents. Rows: `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R004`.
- **FR-005**: Pack extends only the core ontology. Rows: `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R005`.

## Success Criteria

- **SC-001**: `resources/list` includes `skill://` and `ontology://`; `prompts/list` includes each packaged prompt. Rows: `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R001`.
- **SC-002**: Declare access contracts for the competency reads of archimate-mcp. Rows: `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R002`.
- **SC-005**: No pack term redeclares a core term and no retired IRI base remains. Rows: `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R005`.

## Assumptions

- The external system is reachable with operator-supplied credentials.
- The SDK and engine contracts the rows cite are at the floors declared in `pyproject.toml`.

## Traceability

| Label | Rows | Design section | Test ID | Evidence |
|---|---|---|---|---|
| FR-001 | `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R001` | [plan.md](plan.md) | T-001 | [test-spec.md](test-spec.md) |
| FR-002 | `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R002` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
| FR-005 | `CONN-ARCHIMATE-MCP-CONNECTOR-CONTENT-R005` | [plan.md](plan.md) | T-002 | [test-spec.md](test-spec.md) |
