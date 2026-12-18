from services.ingestion_service import IngestionService

service = IngestionService()

service.ingest(
    file_path="storage/uploads/sample.pdf",
    file_name="sample.pdf",
    session_id="test_session"
)

print("DONE")