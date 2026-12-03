"""Governed import sink: a released exchange document replaces the model file."""

from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from scion_sdk.config import setting
from scion_sdk.writeback_sinks.core import (
    WritebackContext,
    WritebackResult,
    register_sink,
)
from scion_sdk.writeback_sinks.release import ReleasedChangeSet

from archimate_mcp.api.archimate_model import ArchiMateModel
from archimate_mcp.exchange_document import file_revision, revision_of

CHANGE_SET_NOT_RELEASED = "CHANGE_SET_NOT_RELEASED"
PAYLOAD_DIGEST_MISMATCH = "PAYLOAD_DIGEST_MISMATCH"
MODEL_REVISION_CONFLICT = "MODEL_REVISION_CONFLICT"
PROPOSAL_INVALID = "PROPOSAL_INVALID"


class ExchangeImportRefused(RuntimeError):
    """The import was refused before the model file changed; ``code`` says why."""

    def __init__(self, code: str, detail: str = "") -> None:
        self.code = code
        super().__init__(f"{code}: {detail}" if detail else code)


class ExchangeImportSink:
    """Executes a released change set that carries one exchange document.

    A proposal holds ``document``, its SHA-256 ``digest`` and the ``base_revision``
    of the model it was written against. The document is parsed by the hardened
    reader of ``ArchiMateModel.from_open_exchange`` and replaces the model file
    atomically (temporary file, then rename).
    """

    domain = "archimate-exchange"
    enable_flag = "ARCHIMATE_ENABLE_EXCHANGE_IMPORT"
    risk_tier = "high_stakes"

    def run(
        self, ctx: WritebackContext, ops: dict[str, Any], *, dry_run: bool
    ) -> WritebackResult:
        result = WritebackResult(target=self.domain)
        proposal = ops.get("proposal")
        if dry_run:
            digest = proposal.get("digest") if isinstance(proposal, Mapping) else None
            result.proposals.append({"op": "replace_model", "digest": digest})
            return result
        outcome = self.execute(ops.get("_release"), proposal, ops.get("model_path"))
        result.enriched += 1
        result.proposals.append(
            {"op": "replace_model", "revision": outcome["revision"]}
        )
        return result

    def execute(
        self, release: object, proposal: object, model_path: str | None = None
    ) -> dict[str, str]:
        """Replace the model file with the proposal's document; return the new revision."""
        if not isinstance(release, ReleasedChangeSet):
            raise ExchangeImportRefused(CHANGE_SET_NOT_RELEASED)
        if not isinstance(proposal, Mapping):
            raise ExchangeImportRefused(PROPOSAL_INVALID, "no proposal")
        document = proposal.get("document")
        digest = proposal.get("digest")
        base_revision = proposal.get("base_revision")
        if not (
            isinstance(document, str)
            and isinstance(digest, str)
            and isinstance(base_revision, str)
        ):
            raise ExchangeImportRefused(
                PROPOSAL_INVALID, "document, digest and base_revision are required"
            )
        payload = document.encode("utf-8")
        if hashlib.sha256(payload).hexdigest() != digest:
            raise ExchangeImportRefused(PAYLOAD_DIGEST_MISMATCH)
        target = str(model_path or setting("ARCHI_MODEL_PATH", "./model.archimate"))
        if file_revision(target) != base_revision:
            raise ExchangeImportRefused(MODEL_REVISION_CONFLICT)
        self._replace(target, payload)
        return {"revision": revision_of(payload)}

    @staticmethod
    def _replace(target: str, payload: bytes) -> None:
        directory = Path(target).resolve().parent
        descriptor, temporary = tempfile.mkstemp(dir=directory, suffix=".import")
        try:
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(payload)
            ArchiMateModel.from_open_exchange(temporary)
            os.replace(temporary, target)
        except BaseException:
            Path(temporary).unlink(missing_ok=True)
            raise


def register_exchange_import_sink(_context: object = None) -> None:
    """Register the sink with the SDK write-back runner (idempotent)."""
    register_sink(ExchangeImportSink())
