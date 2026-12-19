"""Load the eval reports into the eval Qdrant collection.

    python -m evals.ingest_eval_data

Drops and recreates the `health_eval` collection (never the app's own
collection), then ingests every report in manifest.json through the app's
IngestionService, so chunking and embedding match production exactly.
"""

import json

from evals.common import (  # sets COLLECTION_NAME first
    EVAL_COLLECTION, MANIFEST_FILE, REPORTS_DIR, assert_eval_collection,
)

assert_eval_collection()

from services.ingestion_service import IngestionService  # noqa: E402
from vectordb.qdrant_service import QdrantService  # noqa: E402


def main():
    manifest = json.loads(MANIFEST_FILE.read_text(encoding="utf-8"))

    qdrant = QdrantService()
    if qdrant.client.collection_exists(EVAL_COLLECTION):
        qdrant.client.delete_collection(EVAL_COLLECTION)
        print(f"Dropped existing collection {EVAL_COLLECTION!r}")

    service = IngestionService()  # recreates the collection

    for entry in manifest:
        service.ingest(
            file_path=str(REPORTS_DIR / entry["file"]),
            file_name=entry["file"],
            session_id=entry["session_id"],
        )

    count = qdrant.client.count(EVAL_COLLECTION).count
    targets = sum(e["role"] == "target" for e in manifest)
    print(f"Ingested {len(manifest)} reports ({targets} target, "
          f"{len(manifest) - targets} decoy) -> {count} chunks "
          f"in {EVAL_COLLECTION!r}")


if __name__ == "__main__":
    main()
