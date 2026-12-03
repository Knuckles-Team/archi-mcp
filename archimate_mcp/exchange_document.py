"""The model as one Open Exchange Format document and its content revision."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

from archimate_mcp.api.archimate_model import ArchiMateModel

#: Revision of a model that has no file yet: the digest of no bytes.
EMPTY_REVISION = hashlib.sha256(b"").hexdigest()


def revision_of(document: bytes) -> str:
    """The revision of a document: SHA-256 of its bytes as 64 lowercase hex characters."""
    return hashlib.sha256(document).hexdigest()


def render_exchange_document(model: ArchiMateModel) -> tuple[str, str]:
    """Return ``(document, revision)`` for ``model``.

    The document is the output of ``ArchiMateModel.to_open_exchange`` as text.
    """
    descriptor, name = tempfile.mkstemp(suffix=".xml")
    os.close(descriptor)
    try:
        model.to_open_exchange(name)
        payload = Path(name).read_bytes()
    finally:
        Path(name).unlink(missing_ok=True)
    return payload.decode("utf-8"), revision_of(payload)


def file_revision(path: str) -> str:
    """Revision of the model stored at ``path``; a missing file has the empty revision."""
    if not Path(path).is_file():
        return EMPTY_REVISION
    return render_exchange_document(ArchiMateModel.from_open_exchange(path))[1]
